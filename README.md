# PDF to Word — Convertitore Automatico per macOS

Monitora automaticamente la cartella **Downloads** del tuo Mac e converte ogni nuovo file PDF in un documento Word (`.docx`) editabile, salvandolo nella stessa cartella.

## Funzionamento

```
~/Downloads/documento.pdf  ──▶  ~/Downloads/documento.docx
```

Il programma usa:
- **watchdog** per rilevare nuovi file PDF in tempo reale
- **pdf2docx** per la conversione da PDF a Word
- **launchd** di macOS per avviarsi automaticamente al login

---

## Requisiti

| Componente | Versione minima |
|---|---|
| macOS | 11 Big Sur o successivo |
| Python | 3.11+ |

---

## Installazione passo-passo

### 1. Clona o scarica il progetto

```bash
git clone <URL-del-repo> ~/pdf-to-word
cd ~/pdf-to-word
```

Oppure scarica lo ZIP dalla pagina del progetto ed estrailo in `~/pdf-to-word`.

---

### 2. Installa Python (se non è già presente)

Verifica la versione installata:

```bash
python3 --version
```

Se Python 3.11 o superiore non è installato, scaricalo da [python.org](https://www.python.org/downloads/macos/) oppure usa Homebrew:

```bash
brew install python@3.11
```

---

### 3. Crea un ambiente virtuale e installa le dipendenze

```bash
cd ~/pdf-to-word
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

> **Nota:** `pdf2docx` potrebbe richiedere alcuni minuti per installarsi perché scarica dipendenze pesanti (es. PyMuPDF).

---

### 4. Prova manuale (opzionale)

Prima di configurare l'avvio automatico, verifica che lo script funzioni:

```bash
source venv/bin/activate
python3 pdf_to_word.py
```

Copia un file PDF nella cartella Downloads: in pochi secondi dovrebbe apparire il corrispondente `.docx`. Premi `Ctrl+C` per interrompere.

---

### 5. Configura l'avvio automatico con launchd

#### 5a. Prepara il file `.plist`

Apri il file `com.user.pdf-to-word.plist` e **sostituisci `NOME_UTENTE`** con il tuo nome utente macOS (quello che appare nella cartella `/Users/`):

```bash
# Scopri il tuo nome utente
whoami
```

Poi esegui la sostituzione automatica (o falla manualmente con un editor):

```bash
UTENTE=$(whoami)
sed -i '' "s/NOME_UTENTE/${UTENTE}/g" com.user.pdf-to-word.plist
```

#### 5b. Copia il `.plist` nella cartella LaunchAgents

```bash
cp com.user.pdf-to-word.plist ~/Library/LaunchAgents/
```

#### 5c. Carica l'agente launchd

```bash
launchctl load ~/Library/LaunchAgents/com.user.pdf-to-word.plist
```

Il monitor si avvierà subito e si riavvierà automaticamente a ogni login.

---

## Comandi utili

### Controllare lo stato del servizio

```bash
launchctl list | grep pdf-to-word
```

Un numero nella seconda colonna (PID) indica che il processo è attivo.

### Leggere i log

```bash
# Log applicazione (rotazione automatica)
tail -f ~/Library/Logs/pdf_to_word.log

# Log stdout del processo launchd
tail -f ~/Library/Logs/pdf_to_word_stdout.log

# Log stderr del processo launchd
tail -f ~/Library/Logs/pdf_to_word_stderr.log
```

### Fermare il servizio

```bash
launchctl unload ~/Library/LaunchAgents/com.user.pdf-to-word.plist
```

### Riavviare il servizio

```bash
launchctl unload ~/Library/LaunchAgents/com.user.pdf-to-word.plist
launchctl load   ~/Library/LaunchAgents/com.user.pdf-to-word.plist
```

### Disinstallare completamente

```bash
launchctl unload ~/Library/LaunchAgents/com.user.pdf-to-word.plist
rm ~/Library/LaunchAgents/com.user.pdf-to-word.plist
rm -rf ~/pdf-to-word
```

---

## Struttura del progetto

```
pdf-to-word/
├── pdf_to_word.py              # Script principale
├── requirements.txt            # Dipendenze Python
├── com.user.pdf-to-word.plist  # Configurazione launchd
└── README.md                   # Questa guida
```

---

## Risoluzione dei problemi

### Il file .docx non viene creato

1. Controlla i log: `tail -f ~/Library/Logs/pdf_to_word.log`
2. Verifica che il percorso Python nel `.plist` sia corretto:
   ```bash
   ls ~/pdf-to-word/venv/bin/python3
   ```
3. Assicurati che le dipendenze siano installate nel venv corretto:
   ```bash
   ~/pdf-to-word/venv/bin/pip list | grep -E "watchdog|pdf2docx"
   ```

### Il servizio non parte al login

Verifica che il `.plist` sia nella cartella giusta e abbia i permessi corretti:

```bash
ls -l ~/Library/LaunchAgents/com.user.pdf-to-word.plist
```

Se necessario, correggi i permessi:

```bash
chmod 644 ~/Library/LaunchAgents/com.user.pdf-to-word.plist
```

### PDF protetti da password

`pdf2docx` non può convertire PDF con password di protezione dalla modifica/copia. In tal caso nel log apparirà un messaggio di errore.

### macOS chiede autorizzazione per accedere alla cartella Downloads

Vai in **Impostazioni di Sistema → Privacy e sicurezza → File e cartelle** e assicurati che Python (o il terminale) abbia accesso alla cartella Downloads.

---

## Limitazioni note

- I PDF con layout molto complessi (tabelle annidate, colonne multiple) potrebbero non essere convertiti perfettamente.
- I PDF composti solo da immagini scansionate (senza testo selezionabile) producono un `.docx` con sole immagini, non testo editabile. Per questi casi è necessario un OCR aggiuntivo (es. `pytesseract`).
- Il monitor osserva solo il primo livello della cartella Downloads (non le sottocartelle).

---

## Licenza

Distribuito sotto licenza MIT. Usa, modifica e condividi liberamente.
