# MeshCore Secure Community

**Firmware sperimentale / Experimental firmware — v1.19.0c**

[Italiano](#italiano) · [English](#english) · [Build / Compilazione](BUILD.md) · [Technical design](SECURE.md)

## Italiano

MeshCore Secure Community è un'estensione indipendente del firmware [MeshCore](https://github.com/meshcore-dev/MeshCore) dedicata a gruppi privati con crittografia autenticata. Si basa sui sorgenti ufficiali del commit `cc2c3fa0e7e4af94dc0baeb966501174dc1538cf`. Non è un progetto ufficiale MeshCore.

### Novità

- Crittografia ChaCha20-Poly1305 (AEAD) per messaggi e dati dei soli gruppi Secure, con derivazione della chiave tramite HKDF-SHA256.
- Selezione della modalità Secure tramite il nome `<NomeCanale>`, senza modifiche all'app MeshCore ufficiale.
- Intestazione del canale in negativo sul display del dispositivo, anche senza collegamento all'app, solo dopo autenticazione e decifratura Secure riuscite. I messaggi ordinari mantengono la visualizzazione originale.
- Conservazione del comportamento tradizionale per messaggi diretti, gruppi ordinari e scoperta della rete.
- Riscontro dei percorsi di più ripetitori per lo stesso messaggio Secure nell'app BLE, quando il dispositivo riceve le proprie trasmissioni inoltrate dalla rete.
- Data del firmware generata automaticamente in fase di integrazione (UTC).
- Controlli automatici di compilazione, vettori crittografici, rifiuto di pacchetti alterati e compatibilità del formato.

### Compatibilità e dispositivi collaudati

Ultimo collaudo su hardware: 30 dicembre 2026, inclusa l'indicazione visiva basata sull'esito effettivo della decifratura Secure su OLED ed e-paper.

| Modello | Variante | Esito su hardware |
| --- | --- | --- |
| Heltec WiFi LoRa 32 V3 | BLE companion | Collaudato |
| ThinkNode M1 | BLE companion | Collaudato |
| Seeed Studio Wio Tracker L1 Pro | BLE companion | Collaudato |

Il firmware mantiene la retrocompatibilità con le comunicazioni MeshCore tradizionali: messaggi diretti e gruppi normali continuano a usare i protocolli originali. I gruppi Secure, invece, **non sono interoperabili con il firmware ufficiale**: mittente e destinatario devono usare il firmware Secure e la stessa chiave. I ripetitori MeshCore standard possono inoltrare i pacchetti senza decifrarli; non occorre sostituire ogni ripetitore. Non si dichiara compatibilità verificata con altre schede o varianti.

### Come usare la crittografia Secure

1. Esegui un backup privato di identità e configurazione. Prima di aggiornare, elimina i vecchi gruppi Secure e gli eventuali gruppi ordinari già denominati con delimitatori angolari; aggiorna tutti i dispositivi partecipanti con il firmware per il modello esatto.
2. Nell'app MeshCore crea un nuovo gruppo privato, ad esempio `<Prova>`. Il nome deve iniziare con `<` e terminare con `>`, con almeno un carattere tra i due (massimo 31 byte UTF-8 per il nome completo).
3. Genera una chiave casuale dedicata di **16 byte** (128 bit), utilizzando un generatore crittograficamente sicuro. Inseriscila nel campo chiave del gruppo nel formato accettato dall'app. Non derivarla dal nome del gruppo e non riutilizzare chiavi di altri canali.
4. Configura lo stesso nome e la stessa chiave sui dispositivi Secure partecipanti; condividi la chiave soltanto attraverso un canale privato e fidato.
5. Invia un breve messaggio di prova. Per comunicare con dispositivi ufficiali, usa un gruppo ordinario separato oppure i messaggi diretti.

Per generare localmente una chiave in esadecimale (32 caratteri):

```bash
python -c "import secrets; print(secrets.token_hex(16))"
```

**Migrazione:** la precedente sintassi `*Nome#` è disattivata e viene rifiutata, non convertita in AES. Il firmware precedente e quello ufficiale non riconoscono i nuovi delimitatori come Secure: non configurare mai su tali dispositivi il nuovo gruppo con la chiave Secure. Ricrea i gruppi con nuove chiavi casuali dedicate.

Non pubblicare chiavi, QR di invito o schermate che le contengano. Il limite del testo Secure è al massimo 140 byte UTF-8 e si riduce con la lunghezza del nome del mittente. Non è prevista frammentazione. La modalità non ricade automaticamente su AES.

### Note di sicurezza

Si tratta di un firmware sperimentale, non sottoposto a un audit indipendente. La chiave a 256 bit usata dall'algoritmo deriva da una PSK di 128 bit; qualunque membro che possieda la chiave può impersonare un altro membro. Non c'è protezione persistente contro il replay, né forward secrecy. I nonce casuali dipendono dall'entropia del dispositivo. Il riscontro BLE espone intenzionalmente una rappresentazione AES/MAC locale del proprio messaggio per compatibilità con l'app (mai trasmessa via radio). Usa solo client BLE fidati.

La scoperta di contatti e ripetitori resta attiva secondo le impostazioni del dispositivo. Le notifiche di scoperta sono configurabili dal dispositivo, indipendentemente dalla crittografia Secure.

### Sorgenti e compilazione

Questo repository è distribuito senza firmware precompilati, release binarie o artefatti scaricabili di GitHub Actions. I sorgenti upstream vengono recuperati al commit indicato e modificati da `integrate.py`. Vedi [BUILD.md](BUILD.md) per compilazione locale, verifiche e installazione; [SECURE.md](SECURE.md) descrive il formato e i limiti tecnici.

## English

MeshCore Secure Community is an independent firmware extension for [MeshCore](https://github.com/meshcore-dev/MeshCore), providing authenticated encryption for private groups. It is based on upstream commit `cc2c3fa0e7e4af94dc0baeb966501174dc1538cf` and is not an official MeshCore project.

### What's new

- ChaCha20-Poly1305 authenticated encryption (AEAD) for Secure group messages and data, with HKDF-SHA256 key derivation.
- Secure mode selected by an angle-delimited group name (`<ChannelName>`); no changes to the official MeshCore app.
- Inverted channel header on device displays, including when disconnected from the app, only after successful Secure authentication and decryption. Ordinary message previews remain unchanged.
- Original behavior retained for direct messages, ordinary groups and network discovery.
- Multiple repeater path reports for the same Secure message in the BLE app when a device receives its own transmissions relayed by the network.
- Firmware build date generated at integration time (UTC).
- Automated build checks, cryptographic known-answer tests, tamper rejection and wire-format compatibility checks.

### Compatibility and tested hardware

Latest hardware validation: 30 December 2026, including the visual indication based on actual Secure decryption results on OLED and e-paper.

| Device | Variant | Hardware test |
| --- | --- | --- |
| Heltec WiFi LoRa 32 V3 | BLE companion | Tested |
| ThinkNode M1 | BLE companion | Tested |
| Seeed Studio Wio Tracker L1 Pro | BLE companion | Tested |

The firmware retains backward compatibility for ordinary MeshCore communications: direct messages and regular groups keep their original protocols. **Secure groups are deliberately not interoperable with stock firmware**: both endpoints must use Secure firmware and the same key. Standard MeshCore repeaters can forward these packets without decrypting them; upgrading every repeater is not required. Other boards and variants have not been validated.

### Using Secure encryption

1. Back up identity and configuration privately. Before upgrading, remove old Secure groups and any ordinary groups already using angle delimiters; update all participating devices with firmware for their exact models.
2. In the MeshCore app, create a new private group such as `<Test>`. The name must start with `<` and end with `>`, with at least one character in between (maximum 31 UTF-8 bytes for the full name).
3. Generate a dedicated random **16-byte** (128-bit) key using a cryptographically secure generator. Enter it in the group key field using the format accepted by your app. Never derive it from a group name or reuse a key from another channel.
4. Configure the same name and key on participating Secure devices; share the key only through a trusted private channel.
5. Send a short test message. Use a separate ordinary group or direct messages to communicate with stock devices.

Generate a key locally as 32 hexadecimal characters:

```bash
python -c "import secrets; print(secrets.token_hex(16))"
```

**Migration:** the former `*Name#` syntax is disabled and rejected, never downgraded to AES. Older and stock firmware do not recognize the new delimiters as Secure: never configure the new group with its Secure key on those devices. Recreate groups with fresh dedicated random keys.

Never publish keys, invitation QR codes or screenshots containing them. Secure text permits at most 140 UTF-8 bytes, with a lower limit depending on sender-name length. Fragmentation is not supported. Secure mode does not fall back to AES.

### Security notes

Experimental firmware; no independent security audit. The 256-bit cipher key is derived from a 128-bit PSK. Any group key holder can impersonate another member. Persistent replay protection and forward secrecy are not provided. Random nonces depend on hardware entropy. BLE message feedback intentionally exposes a local AES/MAC representation of the device's own message for app compatibility (never transmitted over RF). Use trusted BLE clients only.

Contact and repeater discovery remains available according to device settings. Discovery notifications can be configured on the device independently of Secure encryption.

### Source and build

This repository ships no precompiled firmware, binary releases or downloadable GitHub Actions artifacts. The pinned upstream source is fetched and patched by `integrate.py`. See [BUILD.md](BUILD.md) for local builds, checks and installation; [SECURE.md](SECURE.md) documents the wire format and technical limitations.

### Credits / Riconoscimenti

Based on MeshCore by Scott Powell / rippleradios.com and its contributors. The upstream MIT notice is preserved in [LICENSE-UPSTREAM](LICENSE-UPSTREAM). Third-party dependencies retain their respective licenses.

Community modifications are distributed under the [MIT License](LICENSE). / Le modifiche Community sono distribuite secondo la [licenza MIT](LICENSE).
