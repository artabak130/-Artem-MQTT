# APK reverse-engineering: key findings

Scope: static analysis of all six DEX files with JADX 1.5.3. No APK execution and no real payment tests were performed.

## Executive conclusion

The decompiled application behaves like a demonstration POS terminal controlled through MQTT. The inspected app code does not show a Sber acquiring SDK/API integration, a call to a Sber application, or EMV card processing. The UI contains Sber branding, but branding is not proof of bank integration.

BuildConfig identifies the application as `com.aistudio.posterminal.uxkaqd`, build type `debug`, version `1.0` (`sources/com/example/BuildConfig.java:5-10`).

## MQTT connection

- Default broker: `tcp://broker.emqx.io:1883` (`MainActivity.java:387-388`). This is plain TCP, not TLS.
- MQTT client ID: `pos_terminal_native_<6 chars>` (`MainActivity.java:404-408`).
- Options: clean session, 8-second connection timeout, 60-second keepalive, automatic reconnect (`MainActivity.java:409-413`).
- Subscribes to the payment topic and bank-app topic (`MainActivity.java:493-507`).
- On first launch with default `optimarket/pay`, it generates a six-character lowercase suffix and stores `optimarket/pay_<suffix>` and `optimarket/done_<suffix>` (`MainActivity.java:188-208`).

This suffix-generation logic explains the previously captured topic pair `optimarket/pay_d2d4ab` and `optimarket/done_d2d4ab`. The shared bank topic in that capture was `optimarket/bank_app`.

## Incoming message formats

The message handler accepts text on either subscribed topic (`MainActivity.java:423-435`):

1. If payload contains `touser=`, it parses the text after that marker as a numeric balance and passes it to the UI (`MainActivity.java:436-445`).
2. If payload contains `payment_request`, it extracts a numeric `amount` field. If parsing fails, it silently defaults to 100.0 (`MainActivity.java:447-456`).
3. If payload contains `cancel`, it invokes the local cancel callback (`MainActivity.java:458-464`).
4. If payload contains `web_qr_pay_click`, it switches the local UI into its QR-payment flow (`MainActivity.java:466-469`).

The parser uses substring checks and a regular expression, not strict JSON/schema validation. It does not check a request ID, currency, merchant, signature, or transaction status.

## Outgoing payment result

After the local flow reaches the completion callback, the app publishes:

```json
{"type":"payment_done","amount":123.0}
```

The topic is the configured `mqtt_pub_topic`; the payload contains only type and amount, with no request ID or bank transaction identifier (`MainActivity.java:514-544`).

## Why this is not proof of a real card payment

- NFC reader mode is enabled, but the callback receives a `Tag` and does not read its ID, exchange APDUs, or perform EMV processing (`MainActivity.java:283-312`).
- The NFC callback only invokes the app's local `onNfcCardTapped` handler.
- For amounts below 3000, the local NFC handler calls the success-processing path directly (`MainActivityKt$TerminalApp$2$1.java:168-177`).
- The `touser=<balance>` message is compared with the requested amount; sufficient balance sets the local success flag, insufficient balance sets an error (`MainActivityKt$TerminalApp$2$1.java:155-164`).
- The inspected app package contains no Sber package launch or acquiring API call. The app's own source references internal activities and external social links, not a Sber payment SDK.

Therefore an MQTT `payment_done` message from this app means its own UI flow reached a locally defined success state. It is not authoritative confirmation that a bank processed or settled a payment.

## Settings bug found

The connection code reads the bank topic from preference key `mqtt_bank_topic` (`MainActivity.java:402-403`), and the settings UI also loads that key. But the settings save handler writes the value under `bank_app_topic` (`MainActivityKt.java:9691-9700`). These keys differ, so a custom bank topic entered in settings will not reliably be used after reconnect/restart; the connection falls back to the old value or `optimarket/bank_app`.

## Network inventory

The custom app package's direct networking is MQTT. The generic report's many OkHttp/Okio/Retrofit matches are mostly bundled dependency classes, not evidence that the app itself calls those libraries. URLs found in app code are mostly Pixabay/Unsplash media assets and social links. No Sber API hostname was found in the custom app source.

## Files to inspect

- `sources/com/example/MainActivity.java` — MQTT client, topics, message parsing, result publish, NFC reader mode.
- `sources/com/example/MainActivityKt.java` — terminal UI, local success/error logic, settings persistence.
- `sources/com/example/MainActivityKt$TerminalApp$2$1.java` — MQTT callbacks connected to local payment flow.
- `sources/com/example/AmountInputActivity.java` and `AmountInputActivityKt.java` — amount entry and receipt UI.
- `sources/com/example/BuildConfig.java` — package/build metadata.

Static analysis only. Decompiled code can contain reconstruction errors; conclusions should be confirmed against the original APK and, where appropriate, controlled test traffic. Do not use the public broker for real payment data.
