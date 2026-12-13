from pathlib import Path
import sys

root = Path(sys.argv[1])
main_path = root / "com/example/MainActivity.smali"
callback_path = root / "com/example/MainActivity$connectMqttService$1.smali"
main = main_path.read_text(encoding="utf-8")
callback = callback_path.read_text(encoding="utf-8")

# Publish a retained offline state before an intentional client disconnect.
needle = "    invoke-virtual {v0}, Lorg/eclipse/paho/client/mqttv3/MqttClient;->disconnect()V\n"
assert main.count(needle) == 1, "MQTT disconnect point not found"
main = main.replace(needle, "    invoke-virtual {p0}, Lcom/example/MainActivity;->publishTerminalOffline()V\n" + needle, 1)

# Retained Last Will on a unique presence topic.
needle = "    invoke-virtual {v3, v7}, Lorg/eclipse/paho/client/mqttv3/MqttConnectOptions;->setAutomaticReconnect(Z)V\n"
assert main.count(needle) == 1, "MQTT reconnect configuration not found"
will = r'''
    # Last Will: publish offline status after an unexpected disconnect.
    new-instance v6, Ljava/lang/StringBuilder;
    invoke-direct {v6}, Ljava/lang/StringBuilder;-><init>()V
    const-string v7, "{\"type\":\"terminal_offline\",\"terminalId\":\""
    invoke-virtual {v6, v7}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;
    move-result-object v6
    invoke-virtual {v6, v0}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;
    move-result-object v6
    const-string v7, "\"}"
    invoke-virtual {v6, v7}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;
    move-result-object v6
    invoke-virtual {v6}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;
    move-result-object v6
    sget-object v7, Lkotlin/text/Charsets;->UTF_8:Ljava/nio/charset/Charset;
    invoke-virtual {v6, v7}, Ljava/lang/String;->getBytes(Ljava/nio/charset/Charset;)[B
    move-result-object v8
    const-string v7, "optimarket/presence/"
    invoke-virtual {v7, v0}, Ljava/lang/String;->concat(Ljava/lang/String;)Ljava/lang/String;
    move-result-object v7
    const/4 v6, 0x1
    invoke-virtual {v3, v7, v8, v6, v6}, Lorg/eclipse/paho/client/mqttv3/MqttConnectOptions;->setWill(Ljava/lang/String;[BIZ)V
'''
main = main.replace(needle, needle + will, 1)

# Subscribe to the terminal-specific handshake topic, then publish online presence.
needle = "    invoke-virtual {v0, p3}, Lorg/eclipse/paho/client/mqttv3/MqttClient;->subscribe(Ljava/lang/String;)V\n"
assert main.count(needle) == 1, "Bank-topic subscription not found"
handshake = r'''
    invoke-virtual {v0}, Lorg/eclipse/paho/client/mqttv3/MqttClient;->getClientId()Ljava/lang/String;
    move-result-object v1
    const-string v2, "optimarket/handshake/"
    invoke-virtual {v2, v1}, Ljava/lang/String;->concat(Ljava/lang/String;)Ljava/lang/String;
    move-result-object v1
    invoke-virtual {v0, v1}, Lorg/eclipse/paho/client/mqttv3/MqttClient;->subscribe(Ljava/lang/String;)V
    invoke-virtual {p0}, Lcom/example/MainActivity;->publishTerminalPresence()V
'''
main = main.replace(needle, needle + handshake, 1)

methods = r'''
.method public final publishTerminalOffline()V
    .registers 7
    :try_start_0
    iget-object v0, p0, Lcom/example/MainActivity;->mqttClient:Lorg/eclipse/paho/client/mqttv3/MqttClient;
    if-eqz v0, :cond_done
    invoke-virtual {v0}, Lorg/eclipse/paho/client/mqttv3/MqttClient;->getClientId()Ljava/lang/String;
    move-result-object v1
    const-string v2, "optimarket/presence/"
    invoke-virtual {v2, v1}, Ljava/lang/String;->concat(Ljava/lang/String;)Ljava/lang/String;
    move-result-object v2
    new-instance v3, Ljava/lang/StringBuilder;
    invoke-direct {v3}, Ljava/lang/StringBuilder;-><init>()V
    const-string v4, "{\"type\":\"terminal_offline\",\"terminalId\":\""
    invoke-virtual {v3, v4}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;
    move-result-object v3
    invoke-virtual {v3, v1}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;
    move-result-object v3
    const-string v4, "\"}"
    invoke-virtual {v3, v4}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;
    move-result-object v3
    invoke-virtual {v3}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;
    move-result-object v3
    new-instance v4, Lorg/eclipse/paho/client/mqttv3/MqttMessage;
    sget-object v5, Lkotlin/text/Charsets;->UTF_8:Ljava/nio/charset/Charset;
    invoke-virtual {v3, v5}, Ljava/lang/String;->getBytes(Ljava/nio/charset/Charset;)[B
    move-result-object v5
    invoke-direct {v4, v5}, Lorg/eclipse/paho/client/mqttv3/MqttMessage;-><init>([B)V
    const/4 v5, 0x1
    invoke-virtual {v4, v5}, Lorg/eclipse/paho/client/mqttv3/MqttMessage;->setQos(I)V
    invoke-virtual {v4, v5}, Lorg/eclipse/paho/client/mqttv3/MqttMessage;->setRetained(Z)V
    invoke-virtual {v0, v2, v4}, Lorg/eclipse/paho/client/mqttv3/MqttClient;->publish(Ljava/lang/String;Lorg/eclipse/paho/client/mqttv3/MqttMessage;)V
    :try_end_0
    .catch Ljava/lang/Exception; {:try_start_0 .. :try_end_0} :catch_0
    goto :cond_done
    :catch_0
    move-exception v0
    invoke-virtual {v0}, Ljava/lang/Exception;->printStackTrace()V
    :cond_done
    return-void
.end method

.method public final publishTerminalPresence()V
    .registers 7
    :try_start_0
    iget-object v0, p0, Lcom/example/MainActivity;->mqttClient:Lorg/eclipse/paho/client/mqttv3/MqttClient;
    if-eqz v0, :cond_done
    invoke-virtual {v0}, Lorg/eclipse/paho/client/mqttv3/MqttClient;->getClientId()Ljava/lang/String;
    move-result-object v1
    const-string v2, "optimarket/presence/"
    invoke-virtual {v2, v1}, Ljava/lang/String;->concat(Ljava/lang/String;)Ljava/lang/String;
    move-result-object v2
    new-instance v3, Ljava/lang/StringBuilder;
    invoke-direct {v3}, Ljava/lang/StringBuilder;-><init>()V
    const-string v4, "{\"type\":\"terminal_online\",\"terminalId\":\""
    invoke-virtual {v3, v4}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;
    move-result-object v3
    invoke-virtual {v3, v1}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;
    move-result-object v3
    const-string v4, "\"}"
    invoke-virtual {v3, v4}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;
    move-result-object v3
    invoke-virtual {v3}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;
    move-result-object v3
    new-instance v4, Lorg/eclipse/paho/client/mqttv3/MqttMessage;
    sget-object v5, Lkotlin/text/Charsets;->UTF_8:Ljava/nio/charset/Charset;
    invoke-virtual {v3, v5}, Ljava/lang/String;->getBytes(Ljava/nio/charset/Charset;)[B
    move-result-object v5
    invoke-direct {v4, v5}, Lorg/eclipse/paho/client/mqttv3/MqttMessage;-><init>([B)V
    const/4 v5, 0x1
    invoke-virtual {v4, v5}, Lorg/eclipse/paho/client/mqttv3/MqttMessage;->setQos(I)V
    invoke-virtual {v4, v5}, Lorg/eclipse/paho/client/mqttv3/MqttMessage;->setRetained(Z)V
    invoke-virtual {v0, v2, v4}, Lorg/eclipse/paho/client/mqttv3/MqttClient;->publish(Ljava/lang/String;Lorg/eclipse/paho/client/mqttv3/MqttMessage;)V
    :try_end_0
    .catch Ljava/lang/Exception; {:try_start_0 .. :try_end_0} :catch_0
    goto :cond_done
    :catch_0
    move-exception v0
    invoke-virtual {v0}, Ljava/lang/Exception;->printStackTrace()V
    :cond_done
    return-void
.end method

.method public final publishPairAck()V
    .registers 7
    :try_start_0
    iget-object v0, p0, Lcom/example/MainActivity;->mqttClient:Lorg/eclipse/paho/client/mqttv3/MqttClient;
    if-eqz v0, :cond_done
    invoke-virtual {v0}, Lorg/eclipse/paho/client/mqttv3/MqttClient;->getClientId()Ljava/lang/String;
    move-result-object v1
    new-instance v2, Ljava/lang/StringBuilder;
    invoke-direct {v2}, Ljava/lang/StringBuilder;-><init>()V
    const-string v3, "{\"type\":\"pair_ack\",\"terminalId\":\""
    invoke-virtual {v2, v3}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;
    move-result-object v2
    invoke-virtual {v2, v1}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;
    move-result-object v2
    const-string v3, "\"}"
    invoke-virtual {v2, v3}, Ljava/lang/StringBuilder;->append(Ljava/lang/String;)Ljava/lang/StringBuilder;
    move-result-object v2
    invoke-virtual {v2}, Ljava/lang/StringBuilder;->toString()Ljava/lang/String;
    move-result-object v2
    new-instance v3, Lorg/eclipse/paho/client/mqttv3/MqttMessage;
    sget-object v4, Lkotlin/text/Charsets;->UTF_8:Ljava/nio/charset/Charset;
    invoke-virtual {v2, v4}, Ljava/lang/String;->getBytes(Ljava/nio/charset/Charset;)[B
    move-result-object v4
    invoke-direct {v3, v4}, Lorg/eclipse/paho/client/mqttv3/MqttMessage;-><init>([B)V
    const-string v4, "optimarket/handshake_ack"
    invoke-virtual {v0, v4, v3}, Lorg/eclipse/paho/client/mqttv3/MqttClient;->publish(Ljava/lang/String;Lorg/eclipse/paho/client/mqttv3/MqttMessage;)V
    :try_end_0
    .catch Ljava/lang/Exception; {:try_start_0 .. :try_end_0} :catch_0
    goto :cond_done
    :catch_0
    move-exception v0
    invoke-virtual {v0}, Ljava/lang/Exception;->printStackTrace()V
    :cond_done
    return-void
.end method

'''
needle = ".method public final publishPaymentDone(D)V\n"
assert main.count(needle) == 1, "Payment completion method not found"
main = main.replace(needle, methods + needle, 1)

# Allow only this terminal's handshake topic through the callback filter.
needle = "    if-eqz v2, :cond_f7\n"
assert callback.count(needle) == 1, "Callback topic filter not found"
callback = callback.replace(needle, r'''    if-nez v2, :cond_30
    const-string v2, "optimarket/handshake/"
    invoke-virtual {p1, v2}, Ljava/lang/String;->startsWith(Ljava/lang/String;)Z
    move-result v2
    if-eqz v2, :cond_f7
''', 1)

# Acknowledge cashier pairing requests.
needle = "    :try_start_31\n"
assert callback.count(needle) == 1, "MQTT callback body not found"
pair = r'''    # Pairing is handled before the payment/balance parsers.
    move-object v2, v1
    check-cast v2, Ljava/lang/CharSequence;
    const-string v3, "pair_request"
    check-cast v3, Ljava/lang/CharSequence;
    const/4 v4, 0x2
    const/4 v5, 0x0
    const/4 v6, 0x0
    invoke-static {v2, v3, v5, v4, v6}, Lkotlin/text/StringsKt;->contains$default(Ljava/lang/CharSequence;Ljava/lang/CharSequence;ZILjava/lang/Object;)Z
    move-result v2
    if-eqz v2, :cond_pair_skip
    iget-object v2, p0, Lcom/example/MainActivity$connectMqttService$1;->this$0:Lcom/example/MainActivity;
    invoke-virtual {v2}, Lcom/example/MainActivity;->publishPairAck()V
    goto :goto_f7
    :cond_pair_skip
'''
callback = callback.replace(needle, needle + pair, 1)

main_path.write_text(main, encoding="utf-8")
callback_path.write_text(callback, encoding="utf-8")
print("Terminal discovery and handshake patch applied")
