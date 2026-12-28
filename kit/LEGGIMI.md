# MeshCore Secure 1.19.0c — Heltec V3 BLE

Questo strumento aggiorna solo una Heltec V3 con layout OTA compatibile già installato. Non è un installer universale, né un ripristino di fabbrica. M1 e Wio utilizzano invece i rispettivi UF2; vedere BUILD.md alla radice del repository. Non usare dati riservati durante il collaudo.

Prima della migrazione, salva la configurazione ed elimina i vecchi gruppi Secure e quelli ordinari già denominati con delimitatori angolari. Dopo aver aggiornato tutti i partecipanti, ricrea i gruppi `<Nome>` con nuove chiavi dedicate. La vecchia sintassi è rifiutata.

## Windows

1. Prepara la cartella con Flash-V3.bat, flash.py, firmware.bin, partitions.bin e SHA256SUMS secondo BUILD.md. Verifica gli hash, collega l'antenna e alimenta stabilmente la scheda. Scollega altre schede, chiudi monitor seriali e app BLE. Prima dell'aggiornamento conserva un backup privato della configurazione e dell'identità. Lo script salva la sola partizione applicativa.
2. Installa Python 3.12 ed esptool 5.x (ad esempio `py -3.12 -m pip install "esptool>=5,<6"`). Avvia Flash-V3.bat, seleziona la COM della V3. INVIO esegue solo i controlli, con possibili riavvii. Se layout, stato OTA o hash differiscono, fermati. Non usare force.
3. Per installare riavvia lo script e scegli I. Attendi il backup, conserva la cartella backup anche sul NAS e controlla la COM. Digita HELTEC V3 solo se tutto corrisponde. Non scollegare durante scrittura e verifica. firmware.bin è solo l'app; partitions.bin serve al confronto. Lo script non scrive bootloader, tabella, NVS, otadata o filesystem e non esegue erase completo.
4. Dopo la scrittura verificata, riconnetti l'app, controlla avvio, BLE, identità, contatti, canali e comando ver. Deve comparire v1.19.0c con la data UTC dell'integrazione. Ripeti dopo un riavvio.
5. Per tornare indietro scegli R e il backup precedente della stessa V3 e dello stesso slot. Se il bootloader ha selezionato un altro slot o la porta non risponde, fermati. Il ripristino dell'app non annulla modifiche ai canali. Prima di tornare al firmware originale elimina i canali Secure dalla configurazione, altrimenti il firmware originale li tratterà come gruppi AES.

Per il collaudo RF e BLE segui BUILD.md e SECURE.md. Conserva log e backup localmente, senza pubblicare PIN, chiavi o identità.

## English

This Windows installer is for a Heltec V3 with an existing compatible OTA layout only. Prepare the local directory using BUILD.md. Install Python 3.12 and esptool 5.x. Back up identity and configuration privately, then run Flash-V3.bat, select the exact COM port and press Enter for read-only checks. Stop on any unexpected hash, layout or OTA state. Restart and select I to install; retain the app backup and type HELTEC V3 only after checking the device. Do not disconnect until write and verification finish. Reconnect and verify version and build date with ver. To restore, use R with the backup of the same board and slot; remove Secure channels before reverting to stock firmware. Before migrating, back up configuration and remove retired Secure groups and ordinary angle-delimited groups. After updating all participants, recreate `<Name>` groups with fresh dedicated keys. The previous syntax is rejected. Do not use this script on M1 or Wio.
