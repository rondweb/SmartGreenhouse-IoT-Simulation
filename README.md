# Leaftix — Simulador de Estufa IoT (GaiaOS / BioPulse / BioStick)

Bem-vindo! Este simulador gera dados realistas de uma estufa inteligente (microverdes) e envia para o **GaiaOS** e o app **iOS**, usando o protocolo **MQTT**.

Ele foi criado para quem quer testar dashboards, alertas e regras agronômicas **sem precisar de hardware real**. Tudo roda no computador ou via Docker.

---

## 🎯 O que este simulador faz

Imagine que você tem sensores em uma estufa medindo temperatura, umidade, CO2, luz, etc. Em vez de instalar sensores reais, este programa simula tudo e envia os dados por MQTT, exatamente como um dispositivo BioStick faria.

O app iOS e o GaiaOS recebem esses dados e acham que vêm de sensores reais — não há nenhum "modo simulador" no lado deles.

---

## 🚀 Começando (Get Started)

Você tem duas opções:
1. **Docker Compose** (recomendado — mais fácil, não instala nada no seu PC)
2. **Python direto** (se já tem Python instalado)

---

### Opção 1: Docker Compose (recomendado)

#### Passo 1: Instale o Docker e Docker Compose

Se você ainda não tem, instale:

- **Docker**: https://docs.docker.com/get-docker/
- **Docker Compose**: https://docs.docker.com/compose/install/

#### Passo 2: Baixe o projeto

```bash
git clone https://github.com/rondweb/SmartGreenhouse-IoT-Simulation.git
cd SmartGreenhouse-IoT-Simulation
```

#### Passo 3: Suba o simulador

```bash
docker-compose up -d --build
```

Isto inicia dois contêineres:
- **mosquitto** (broker MQTT) na porta `1883`
- **simulator** (o simulador Python) na porta `8085` (API de controle)

Espere uns 10 segundos e verifique se está rodando:

```bash
docker-compose logs -f simulator
```

Você deve ver algo como:
```
[INFO] Simulator started: scenario=01_nominal_microgreens time_scale=60.0x cycle=1.0s
```

#### Passo 4: Veja os dados chegando

Abra um novo terminal e escute os tópicos MQTT:

```bash
# Instale o cliente MQTT se não tiver (Ubuntu/Debian)
sudo apt-get install mosquitto-clients

# Escute toda a telemetria
mosquitto_sub -h localhost -p 1883 -t 'leaftix/+/+/+/telemetry'
```

Você verá mensagens JSON como esta (uma a cada segundo, por zona):

```json
{
  "schema_version": "1.0.0",
  "source": "simulator",
  "scenario_id": "01_nominal_microgreens",
  "device": {
    "device_id": "biostick-sim-zone-a-01",
    "zone_id": "zone-a",
    "crop_profile": "microgreens_sunflower",
    "firmware_version": "sim-0.1.0",
    "rssi_dbm": -62,
    "battery_pct": 94.5
  },
  "timestamp": "2026-12-08T06:05:00.000Z",
  "telemetry": {
    "air_temp_c": 21.1,
    "leaf_temp_c": 21.1,
    "relative_humidity_pct": 63.7,
    "substrate_moisture_pct": 63.5,
    "vpd_kpa": 0.908,
    "dew_point_c": 13.9,
    "co2_ppm": 648,
    "light_klux": 0.07,
    "ppfd_umol_m2_s": 1,
    "energy_wh": 6.3
  },
  "actuators": {
    "ventilation_on": false,
    "irrigation_pump_on": false,
    "curtain_pct": 0
  },
  "quality_flags": {
    "is_interpolated": false,
    "sensor_fault": null
  }
}
```

Pronto! Seus dados estão no ar.

---

### Opção 2: Python direto (sem Docker)

#### Passo 1: Instale o Python

```bash
python3 --version  # deve ser 3.10 ou superior
```

#### Passo 2: Instale um broker MQTT (Mosquitto)

**Ubuntu/Debian:**
```bash
sudo apt-get install mosquitto mosquitto-clients
mosquitto -v -p 1883 &  # roda em segundo plano
```

**macOS:**
```bash
brew install mosquitto
mosquitto -v -p 1883 &
```

#### Passo 3: Instale as dependências Python

```bash
cd /workspace/src
pip3 install -r requirements.txt
```

#### Passo 4: Rode o simulador

```bash
cd /workspace/src
PYTHONPATH=.. python3 main.py --scenario 01_nominal_microgreens --time-scale 60 --cycles 10 --no-api
```

---

## 📡 Como receber os dados no seu cliente (Python, Node.js, etc.)

O simulador publica no tópico:
```
leaftix/{tenant_id}/{site_id}/{zone_id}/telemetry
```

Exemplo real:
```
leaftix/leaftix/gaia-farm-01/zone-a/telemetry
```

Também publica status em:
```
leaftix/{tenant_id}/{site_id}/{zone_id}/status
```

E aceita comandos de atuador em:
```
leaftix/{tenant_id}/{site_id}/{zone_id}/actuators/cmd
```

Abaixo, exemplos práticos para conectar e receber.

---

### Exemplo em Python (receber telemetria)

Crie um arquivo `receber.py`:

```python
import paho.mqtt.client as mqtt
import json

# Configurações
BROKER = "localhost"
PORTA = 1883
TOPICO = "leaftix/+/+/+/telemetry"  # + significa "qualquer coisa" aqui

def ao_conectar(cliente, dados_usuario, flags, codigo_conexao, propriedades=None):
    print("✅ Conectado ao broker MQTT!")
    cliente.subscribe(TOPICO)
    print(f"👂 Escutando: {TOPICO}")

def ao_receber_mensagem(cliente, dados_usuario, mensagem):
    try:
        payload = json.loads(mensagem.payload.decode())
        zona = payload["device"]["zone_id"]
        temp = payload["telemetry"]["air_temp_c"]
        umidade = payload["telemetry"]["relative_humidity_pct"]
        vpd = payload["telemetry"]["vpd_kpa"]
        
        print(f"📊 Zona {zona}: {temp}°C | {umidade}% UR | VPD {vpd} kPa")
    except Exception as e:
        print(f"❌ Erro ao processar mensagem: {e}")

cliente = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
cliente.on_connect = ao_conectar
cliente.on_message = ao_receber_mensagem

print("🔌 Conectando ao broker...")
cliente.connect(BROKER, PORTA, 60)

# Loop para continuar recebendo mensagens
cliente.loop_forever()
```

Instale e rode:

```bash
pip3 install paho-mqtt
python3 receber.py
```

---

### Exemplo em Node.js (receber telemetria)

Crie um arquivo `receber.js`:

```javascript
const mqtt = require('mqtt');

const BROKER = 'mqtt://localhost';
const TOPICO = 'leaftix/+/+/+/telemetry';

const cliente = mqtt.connect(BROKER);

cliente.on('connect', () => {
  console.log('✅ Conectado ao broker MQTT!');
  cliente.subscribe(TOPICO, (err) => {
    if (!err) {
      console.log(`👂 Escutando: ${TOPICO}`);
    }
  });
});

cliente.on('message', (topico, mensagem) => {
  try {
    const dados = JSON.parse(mensagem.toString());
    const zona = dados.device.zone_id;
    const temp = dados.telemetry.air_temp_c;
    const umidade = dados.telemetry.relative_humidity_pct;
    const vpd = dados.telemetry.vpd_kpa;
    
    console.log(`📊 Zona ${zona}: ${temp}°C | ${umidade}% UR | VPD ${vpd} kPa`);
  } catch (e) {
    console.error('❌ Erro ao processar mensagem:', e.message);
  }
});

cliente.on('error', (erro) => {
  console.error('❌ Erro MQTT:', erro);
});
```

Instale e rode:

```bash
npm init -y
npm install mqtt
node receber.js
```

---

### Exemplo em Python (enviar comando de atuador)

Se você quiser ligar a ventilação de uma zona via código:

```python
import paho.mqtt.client as mqtt
import json
import time

BROKER = "localhost"
PORTA = 1883
TOPICO_CMD = "leaftix/leaftix/gaia-farm-01/zone-a/actuators/cmd"

# Comando: ligar ventilação
comando = {
    "ventilation_on": True,
    "irrigation_pump_on": False,
    "curtain_pct": 0
}

cliente = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
cliente.connect(BROKER, PORTA, 60)
cliente.loop_start()

resultado = cliente.publish(TOPICO_CMD, json.dumps(comando))
print(f"📤 Comando enviado: {comando}")

time.sleep(2)
cliente.loop_stop()
cliente.disconnect()
```

---

## 🎭 Como criar o seu próprio cenário

Os cenários ficam no arquivo `src/scenarios.yaml`. Cada cenário define uma história física (ex: onda de calor, risco de fungo, sensor quebrado).

### Estrutura de um cenário

```yaml
meu_cenario_personalizado:
  description: "Minha descrição do que acontece neste cenário"
  random_seed: 99          # número fixo para reproduzir os mesmos resultados
  crop_profile: "microgreens_sunflower"
  zone_id: "zone-a"
  weather_profile: "mediterranean"  # clima externo
  duration_minutes: 120    # quanto tempo dura (em minutos simulados)
  
  events:                  # eventos que acontecem no tempo simulado
    - t_min: 10            # após 10 minutos simulados
      type: "light_spike"  # tipo de evento
      klux: 45.0           # parâmetro do evento
    
    - t_min: 30
      type: "set_weather_profile"
      profile: "cold_front"
  
  faults:                  # falhas injetadas
    - kind: "sensor_stuck"
      sensor: "relative_humidity_pct"
      value: 62.4
      start_t_min: 40      # começa no minuto 40
      end_t_min: 60        # termina no minuto 60
```

### Como usar um cenário

**Via API de controle** (simulador já rodando):

```bash
# Lista cenários disponíveis
curl http://localhost:8085/scenarios

# Muda para outro cenário
curl -X POST http://localhost:8085/control/scenario \
  -H "Content-Type: application/json" \
  -d '{"scenario_id": "02_botrytis_fungal_window"}'
```

**Via linha de comando** (ao iniciar):

```bash
cd /workspace/src
PYTHONPATH=.. python3 main.py --scenario 03_heatwave_vpd_spike --time-scale 60 --cycles 20 --no-api
```

---

### Os 7 cenários prontos

| ID | O que simula | Para testar |
|----|-------------|-------------|
| `01_nominal_microgreens` | Ciclo dia/noite normal, tudo ideal | Dashboard básico, gráficos suaves |
| `02_botrytis_fungal_window` | Noite fria, umidade alta, risco de fungo | Alertas de risco fitossanitário |
| `03_heatwave_vpd_spike` | Onda de calor, VPD alto, substrato seca | Estresse térmico e hídrico |
| `04_sensor_stuck_freeze` | Sensor de umidade travado em 62.4% | Detecção de sensor com falha |
| `05_sensor_spike_outlier` | Leitura absurda isolada (128.5°C) | Filtro de outliers, falso alarme |
| `06_network_dropout_offline` | Nó sai do ar por 20 min | Status online/offline |
| `07_actuator_ineffectiveness` | Ventilação ligada mas não funciona | Falha de atuador |

---

## 🎛️ API de Controle (controlar o simulador remotamente)

A API roda na porta `8085` quando o simulador está ativo.

### Endpoints principais

| Método | URL | Body | O que faz |
|--------|-----|------|-----------|
| `GET` | `/status` | — | Mostra cenário, modo, tempo |
| `GET` | `/scenarios` | — | Lista cenários disponíveis |
| `POST` | `/control/scenario` | `{"scenario_id": "..."}` | Muda o cenário ativo |
| `POST` | `/control/mode` | `{"mode": "local_rules"}` | `local_rules` ou `gaiaos_controlled` |
| `POST` | `/control/time_scale` | `{"time_scale": 60}` | Acelera o tempo (1 = real, 60 = rápido) |
| `POST` | `/control/fault` | Veja abaixo | Injeta uma falha manualmente |

### Exemplos com curl

```bash
# Ver status atual
curl http://localhost:8085/status

# Acelerar 60x (1 hora simulada por minuto real)
curl -X POST http://localhost:8085/control/time_scale \
  -H "Content-Type: application/json" \
  -d '{"time_scale": 60}'

# Modo controlado pelo GaiaOS (atuadores respondem a comandos externos)
curl -X POST http://localhost:8085/control/mode \
  -H "Content-Type: application/json" \
  -d '{"mode": "gaiaos_controlled"}'

# Modo autônomo (simulador decide sozinho)
curl -X POST http://localhost:8085/control/mode \
  -H "Content-Type: application/json" \
  -d '{"mode": "local_rules"}'

# Injetar falha de sensor (umidade travada em 62.4% por 20 minutos)
curl -X POST http://localhost:8085/control/fault \
  -H "Content-Type: application/json" \
  -d '{
    "kind": "sensor_stuck",
    "sensor": "relative_humidity_pct",
    "value": 62.4,
    "start_t_min": 5,
    "end_t_min": 25
  }'

# Injetar falha de rede (nó offline por 15 minutos)
curl -X POST http://localhost:8085/control/fault \
  -H "Content-Type: application/json" \
  -d '{
    "kind": "network_dropout",
    "start_t_min": 10,
    "end_t_min": 25
  }'
```

---

## ⚡ Time-warp (acelerar o tempo)

Por padrão, o simulador roda em **60x**: 1 minuto real = 1 hora simulada. Isto é útil para preencher gráficos de 24h ou 7 dias em poucos minutos.

- `time-scale 1` = tempo real (1 minuto simulado por minuto real)
- `time-scale 60` = 1 hora simulada por minuto real (padrão)
- `time-scale 1440` = 1 dia simulado por minuto real

Exemplo:
```bash
# 24 horas simuladas em apenas 1 minuto real
docker-compose exec simulator python3 main.py --time-scale 1440 --cycles 1440 --no-api
```

---

## 📱 Configurando o cliente iOS / Android / Web

O cliente **não deve saber** que está recebendo dados de um simulador. Basta configurá-lo para se conectar ao broker MQTT nos tópicos Leaftix.

### Configuração típica

| Item | Valor |
|------|-------|
| Broker MQTT | `seu-servidor.com` ou `localhost` |
| Porta | `1883` (ou `9001` para WebSockets) |
| Usuário/Senha | não necessário (anônimo) neste simulador |
| Tópico telemetria | `leaftix/leaftix/gaia-farm-01/+/telemetry` |
| Tópico status | `leaftix/leaftix/gaia-farm-01/+/status` |
| Tópico comando | `leaftix/leaftix/gaia-farm-01/+/actuators/cmd` |
| Tópico ack | `leaftix/leaftix/gaia-farm-01/+/actuators/ack` |

O símbolo `+` é um curinga do MQTT que significa "qualquer zona". Assim você recebe todas as zonas de uma vez.

### Exemplo de payload que o cliente deve interpretar

```json
{
  "schema_version": "1.0.0",
  "device": {
    "device_id": "biostick-sim-zone-a-01",
    "zone_id": "zone-a",
    "crop_profile": "microgreens_sunflower",
    "rssi_dbm": -62,
    "battery_pct": 94.5
  },
  "timestamp": "2026-12-08T06:05:00.000Z",
  "telemetry": {
    "air_temp_c": 21.1,
    "leaf_temp_c": 21.1,
    "relative_humidity_pct": 63.7,
    "substrate_moisture_pct": 63.5,
    "vpd_kpa": 0.908,
    "dew_point_c": 13.9,
    "co2_ppm": 648,
    "light_klux": 0.07,
    "ppfd_umol_m2_s": 1,
    "energy_wh": 6.3
  },
  "actuators": {
    "ventilation_on": false,
    "irrigation_pump_on": false,
    "curtain_pct": 0
  },
  "quality_flags": {
    "is_interpolated": false,
    "sensor_fault": null
  }
}
```

---

## 🛠️ Resolução de problemas

| Problema | Solução |
|----------|---------|
| `Cannot assign requested address` | O broker MQTT não está rodando. Inicie o Mosquitto ou o Docker Compose. |
| Nenhuma mensagem chega | Verifique se está escutando o tópico correto: `leaftix/+/+/+/telemetry`. |
| Erro de certificado SSL ao instalar pacotes | Use `pip3 install --trusted-host pypi.org ...` |
| Quer parar o simulador | `Ctrl+C` no terminal, ou `docker-compose down` |

---

## 11. Estrutura do Projeto

```
/workspace
├── docker-compose.yml      # Sobe Mosquitto + Simulador
├── Dockerfile              # Imagem do simulador
├── mosquitto.conf          # Config do broker MQTT
├── README.md               # Este arquivo
└── src/
    ├── main.py             # Inicia o simulador
    ├── mqtt_manager.py     # Envia/recebe MQTT
    ├── canonical_payload.py # Monta o JSON padrão
    ├── scenario_runner.py  # Carrega cenários
    ├── fault_injector.py   # Injeta falhas
    ├── weather_provider.py # Clima externo
    ├── scenarios.yaml      # Cenários prontos
    └── zones/zone.py       # Física de cada zona
```

---

## 📄 Licença

Este projeto faz parte do ecossistema **Leaftix** — GaiaOS / BioPulse / BioStick.

---

## 🆘 Precisa de ajuda?

Abra uma issue no repositório ou consulte o PR #1 com todas as mudanças implementadas.
