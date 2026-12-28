# Compilazione / Build

## Preparazione / Setup

Linux or WSL, Git, Python 3.11 and a fresh checkout of this repository. Commands are run from the repository root unless stated otherwise. The pinned upstream checkout is local and is not committed here. Do not rerun the integration on an already patched checkout.

Linux o WSL, Git, Python 3.11 e una copia pulita del repository. Eseguire i comandi dalla radice del repository salvo indicazioni diverse. Non ripetere l'integrazione su sorgenti già modificati.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install platformio==6.1.18
git clone https://github.com/meshcore-dev/MeshCore.git upstream
git -C upstream checkout --detach cc2c3fa0e7e4af94dc0baeb966501174dc1538cf
git -C upstream submodule update --init --recursive
cp overlay/src/*.h upstream/src/
(cd upstream && python ../integrate.py && git diff --check)
python tests/ble_log.py upstream
```

The version remains v1.19.0c; the date reflects integration time (UTC). Third-party dependencies may change where upstream does not pin them. The CI workflow contains the mandatory host cryptographic gate and board checks.

La versione rimane v1.19.0c; la data è quella dell'integrazione (UTC). Le dipendenze upstream non fissate possono cambiare. Il workflow contiene i test crittografici obbligatori e le verifiche delle schede.

Before upgrading, remove retired Secure groups and ordinary groups using angle delimiters after backing up configuration; recreate `<Name>` groups with fresh dedicated keys only once all participants are updated.

Prima di aggiornare, salva la configurazione ed elimina i vecchi gruppi Secure e quelli ordinari con delimitatori angolari; ricrea i gruppi `<Nome>` con chiavi nuove dedicate solo dopo aver aggiornato tutti i partecipanti.

## Target

Compile only the exact target corresponding to your hardware. / Compilare solo il target corrispondente al proprio dispositivo.

```bash
(cd upstream && pio run -e Heltec_v3_companion_radio_ble)
(cd upstream && pio run -e ThinkNode_M1_companion_radio_ble)
(cd upstream && pio run -e WioTrackerL1_companion_radio_ble)
```

## Heltec V3

Create an installation directory with the actual application and partition table, not a merged image. / Creare una cartella di installazione con le immagini applicativa e della tabella partizioni, non un'immagine unificata.

```bash
mkdir -p dist
cp kit/* SECURE.md dist/
(cd upstream/.pio/build/Heltec_v3_companion_radio_ble && python ../../../../tests/layout.py)
cp upstream/.pio/build/Heltec_v3_companion_radio_ble/{firmware.bin,partitions.bin} dist/
(cd dist && sha256sum *.bin *.py *.bat *.md > SHA256SUMS)
python -B tests/installer.py dist
```

Transfer the whole local dist directory to Windows. Read [kit/LEGGIMI.md](kit/LEGGIMI.md) before installation. The script requires Python 3.12 and esptool 5.x on Windows and refuses unexpected partition layouts. It is not a first-install or factory-reset tool.

Trasferire tutta la cartella dist locale su Windows e leggere [kit/LEGGIMI.md](kit/LEGGIMI.md). Lo script richiede Python 3.12 ed esptool 5.x su Windows e rifiuta layout inattesi. Non è uno strumento di prima installazione o di ripristino di fabbrica.

## ThinkNode M1 / Wio Tracker L1 Pro

Generate and check the application-only UF2 for each board. Never exchange their files. / Generare e verificare il file UF2 della sola applicazione per ogni scheda, senza scambiare i file.

```bash
m1=upstream/.pio/build/ThinkNode_M1_companion_radio_ble
wio=upstream/.pio/build/WioTrackerL1_companion_radio_ble
python upstream/bin/uf2conv/uf2conv.py "$m1/firmware.hex" -c -o "$m1/firmware.uf2" -f 0xADA52840
python tests/uf2_layout.py "$m1/firmware.uf2" M1
python upstream/bin/uf2conv/uf2conv.py "$wio/firmware.hex" -c -o "$wio/firmware.uf2" -f 0xADA52840
python tests/uf2_layout.py "$wio/firmware.uf2" Wio
```

Use the matching board's existing compatible UF2 bootloader and its documented update mode. These files do not install a bootloader or SoftDevice. Back up identity and configuration privately before updating; retain a known-good firmware for rollback. Verify exact board and firmware version after reboot with the app or the `ver` command.

Usare il bootloader UF2 compatibile già presente sulla scheda e la modalità di aggiornamento documentata per il modello. Questi file non installano bootloader o SoftDevice. Salvare privatamente identità e configurazione e conservare un firmware funzionante per il ripristino. Dopo il riavvio controllare modello, versione e data nell'app o con il comando `ver`.

## Verifiche / Validation

Perform ordinary group and direct-message tests first, then test Secure traffic between two Secure devices on a dedicated test key. Verify legacy endpoints do not decode Secure messages in either direction and check multiple actual repeater paths for a single message; disconnect BLE and check the inverted header on Secure previews only. No sensitive traffic during tests; remove test keys afterwards. See SECURE.md for limitations.

Provare prima gruppi normali e messaggi diretti, poi traffico Secure tra due dispositivi Secure con chiave dedicata di prova. Verificare che gli endpoint ufficiali non decifrino i messaggi Secure in entrambi i sensi e controllare i percorsi di più ripetitori per un singolo messaggio; scollegare BLE e verificare l'intestazione in negativo solo per le anteprime Secure. Evitare contenuti riservati durante le prove ed eliminare le chiavi di prova al termine.
