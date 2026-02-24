#!/usr/bin/env python3
"""
PDF to Word Converter - Sorveglianza automatica della cartella Downloads.

Monitora la cartella Downloads dell'utente e converte automaticamente
ogni nuovo file PDF in formato Word (.docx) editabile.
"""

import logging
import os
import sys
import time
from pathlib import Path

from pdf2docx import Converter
from watchdog.events import FileSystemEventHandler
from watchdog.observers import Observer

# ---------------------------------------------------------------------------
# Configurazione
# ---------------------------------------------------------------------------

DOWNLOADS_DIR = Path.home() / "Downloads"
LOG_FILE = Path.home() / "Library" / "Logs" / "pdf_to_word.log"

# Evita di riprocessare file già convertiti o in conversione
_in_progress: set[str] = set()


# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------

def setup_logging() -> None:
    """Configura il logging su file e su stdout."""
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)

    fmt = "%(asctime)s [%(levelname)s] %(message)s"
    datefmt = "%Y-%m-%d %H:%M:%S"

    logging.basicConfig(
        level=logging.INFO,
        format=fmt,
        datefmt=datefmt,
        handlers=[
            logging.FileHandler(LOG_FILE, encoding="utf-8"),
            logging.StreamHandler(sys.stdout),
        ],
    )


# ---------------------------------------------------------------------------
# Conversione
# ---------------------------------------------------------------------------

def convert_pdf_to_docx(pdf_path: Path) -> None:
    """
    Converte un file PDF in .docx nella stessa cartella.

    Attende che il file sia completamente scritto prima di avviare
    la conversione (utile per download lenti).
    """
    pdf_str = str(pdf_path)

    if pdf_str in _in_progress:
        return
    _in_progress.add(pdf_str)

    try:
        # Aspetta che il file smetta di crescere (download in corso)
        _wait_for_file_stable(pdf_path)

        if not pdf_path.exists():
            logging.warning("File scomparso prima della conversione: %s", pdf_path.name)
            return

        if pdf_path.stat().st_size == 0:
            logging.warning("File vuoto, salto la conversione: %s", pdf_path.name)
            return

        docx_path = pdf_path.with_suffix(".docx")

        if docx_path.exists():
            logging.info("Il file .docx esiste già, salto: %s", docx_path.name)
            return

        logging.info("Inizio conversione: %s", pdf_path.name)
        cv = Converter(pdf_str)
        cv.convert(str(docx_path))
        cv.close()
        logging.info("Conversione completata: %s -> %s", pdf_path.name, docx_path.name)

    except Exception as exc:
        logging.error("Errore durante la conversione di %s: %s", pdf_path.name, exc)
    finally:
        _in_progress.discard(pdf_str)


def _wait_for_file_stable(path: Path, interval: float = 1.0, attempts: int = 30) -> None:
    """
    Attende che la dimensione del file rimanga stabile per due letture
    consecutive, oppure che scadano i tentativi massimi.
    """
    previous_size = -1
    for _ in range(attempts):
        try:
            current_size = path.stat().st_size
        except FileNotFoundError:
            return
        if current_size == previous_size and current_size > 0:
            return
        previous_size = current_size
        time.sleep(interval)


# ---------------------------------------------------------------------------
# Handler watchdog
# ---------------------------------------------------------------------------

class PDFHandler(FileSystemEventHandler):
    """Reagisce agli eventi del filesystem nella cartella Downloads."""

    def _handle(self, path_str: str) -> None:
        path = Path(path_str)
        if path.suffix.lower() == ".pdf":
            convert_pdf_to_docx(path)

    def on_created(self, event) -> None:  # type: ignore[override]
        if not event.is_directory:
            self._handle(event.src_path)

    def on_moved(self, event) -> None:  # type: ignore[override]
        """Gestisce il caso in cui un file viene rinominato con estensione .pdf."""
        if not event.is_directory:
            self._handle(event.dest_path)

    def on_modified(self, event) -> None:  # type: ignore[override]
        """
        Alcuni browser scrivono il PDF e poi lo rinominano; altri aggiornano
        il file esistente. Gestiamo entrambi i casi.
        """
        if not event.is_directory:
            self._handle(event.src_path)


# ---------------------------------------------------------------------------
# Punto di ingresso
# ---------------------------------------------------------------------------

def main() -> None:
    setup_logging()

    if not DOWNLOADS_DIR.exists():
        logging.error("Cartella Downloads non trovata: %s", DOWNLOADS_DIR)
        sys.exit(1)

    logging.info("Avvio monitoraggio cartella: %s", DOWNLOADS_DIR)

    event_handler = PDFHandler()
    observer = Observer()
    observer.schedule(event_handler, str(DOWNLOADS_DIR), recursive=False)
    observer.start()

    try:
        while True:
            time.sleep(2)
    except KeyboardInterrupt:
        logging.info("Interruzione ricevuta, arresto del monitor...")
    finally:
        observer.stop()
        observer.join()
        logging.info("Monitor arrestato.")


if __name__ == "__main__":
    main()
