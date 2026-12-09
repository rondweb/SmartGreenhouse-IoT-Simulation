# Leaftix — Smart Greenhouse IoT Simulator (GaiaOS / BioPulse / BioStick)

Simulador de estufa inteligente adaptado ao ecossistema **Leaftix** para testes do **GaiaOS** e do cliente **iOS**. Gera telemetria realista, determinística e compatível com o contrato de dados BioStick / BioPulse, permitindo validar regras agronômicas, alertas, dashboards e resiliência antes dos testes com hardware físico em campo.

---

## 📋 Índice

1. [Visão Geral](#visão-geral)
2. [Arquitetura Alvo](#arquitetura-alvo)
3. [Pré-requisitos](#pré-requisitos)
4. [Início Rápido com Docker Compose](#início-rápido-com-docker-compose)
5. [Execução Local (sem Docker)](#execução-local-sem-docker)
6. [Contrato de Dados (Payload Canônico)](#contrato-de-dados-payload-canônico)
7. [Tópicos MQTT](#tópicos-mqtt)
8. [Cenários Determinísticos](#cenários-determinísticos)
8.1. [Documentação Completa dos Cenários (Inglês)](docs/scenarios.md)
9. [API de Controle](#api-de-controle)
10. [Injeção de Falhas](#injeção-de-falhas)
11. [Estrutura do Projeto](#estrutura-do-projeto)
12. [Desenvolvimento e Contribuição](#desenvolvimento-e-contribuição)

---

## 1. Visão Geral

O simulador é baseado no repositório [SmartGreenhouse-IoT-Simulation](https://github.com/EndiDani/SmartGreenhouse-IoT-Simulation) e foi customizado para o domínio agronômico da **Leaftix** (microverdes e agricultura em ambiente controlado).

### Principais customizações

| Comportamento | Original | Adaptado (Leaftix) |
|---------------|----------|--------------------|
| Tópicos MQTT | `greenhouse/<zone>/<sensor>/raw` | `leaftix/{tenant}/{site}/{zone}/telemetry`, `/status`, `/actuators/cmd`, `/actuators/ack` |
| Payload | Valores scalares brutos | JSON canônico BioStick / BioPulse (schema v1.0.0) |
| Umidade | Uma variável genérica | UR do ar (`relative_humidity_pct`) + umidade do substrato (`substrate_moisture_pct`) separadas |
| Variáveis agronômicas | Não calculadas | Leaf temp, dew point, VPD, PPFD, energia |
| Ciclo dia/noite | Ausente | Relógio de simulação com fotoperíodo 16h/8h e inércia térmica |
| Clima externo | Difusão apenas entre zonas | Provedor de clima externo (sintético ou replay) |
| Atuadores | Decisão interna do grafo | Modo `local_rules` ou `gaiaos_controlled` (comandos via MQTT) |
| Cenários | Ausente | 7 cenários nomeados com `random_seed` fixo e injeção de falhas |
| Time-warp | Intervalos fixos | `time_scale` configurável (1x a 60x) |
| Infra | Instalação manual | Docker Compose (Mosquitto + simulador) |

---

## 2. Arquitetura Alvo

```
[SmartGreenhouse-IoT-Simulation (Customizado)]
       │ Publica telemetria canônica BioStick/BioPulse + cenários/falhas
       ▼
[Broker MQTT (Mosquitto / EMQX)]
       │ Tópicos padronizados Leaftix
       ▼
[Camada de Ingestão & Motor GaiaOS]
       │ Processa séries temporais, calcula índices, dispara alertas
       ▼
[API / WebSocket / Push Notifications → Cliente iOS]
```

**Premissa:** O GaiaOS e o app iOS não contêm lógica específica para "modo simulador". Toda adaptação de formato, unidades e metadados ocorre dentro do simulador.

---

## 3. Pré-requisitos

### Opção A: Docker Compose (recomendado)
- [Docker](https://docs.docker.com/get-docker/) e [Docker Compose](https://docs.docker.com/compose/install/)

### Opção B: Execução local
- Python 3.10+
- `pip install -r src/requirements.txt`
- Um broker MQTT rodando (ex: Mosquitto na porta 1883)

---

## 4. Início Rápido com Docker Compose

### 4.1 Subir o ambiente

```bash
# Na raiz do repositório
docker-compose up -d --build
```

Isso inicia:
- **mosquitto** na porta `1883` (MQTT) e `9001` (WebSockets)
- **simulator** na porta `8085` (API de controle)

### 4.2 Verificar se está rodando

```bash
docker-compose logs -f simulator
```

Você deverá ver mensagens como:
```
[INFO] Simulator started: scenario=01_nominal_microgreens time_scale=60.0x cycle=1.0s
```

### 4.3 Inspecionar telemetria via MQTT

```bash
# Instalar mosquitto_clients se necessário
mosquitto_sub -h localhost -p 1883 -t 'leaftix/+/+/+/telemetry'
```

Exemplo de payload recebido:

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

### 4.4 Acessar a API de controle

A API roda na porta `8085`:

```bash
# Listar cenários disponíveis
curl http://localhost:8085/scenarios

# Mudar o cenário ativo
curl -X POST http://localhost:8085/control/scenario \
  -H "Content-Type: application/json" \
  -d '{"scenario_id": "02_botrytis_fungal_window"}'

# Mudar o modo de controle dos atuadores
curl -X POST http://localhost:8085/control/mode \
  -H "Content-Type: application/json" \
  -d '{"mode": "gaiaos_controlled"}'

# Acelerar o tempo (60x: 1 hora simulada por minuto real)
curl -X POST http://localhost:8085/control/time_scale \
  -H "Content-Type: application/json" \
  -d '{"time_scale": 60}'
```

---

## 5. Execução Local (sem Docker)

### 5.1 Instalar dependências

```bash
cd /workspace
pip3 install -r src/requirements.txt
```

### 5.2 Iniciar um broker MQTT

```bash
# Exemplo com Mosquitto
mosquitto -v -p 1883
```

### 5.3 Rodar o simulador

```bash
cd /workspace/src
PYTHONPATH=.. python3 main.py \
  --scenario 01_nominal_microgreens \
  --time-scale 60 \
  --cycle 1 \
  --broker localhost \
  --port 1883 \
  --api-port 8085
```

### 5.4 Parar

Pressione `Ctrl+C` para encerrar.

---

## 6. Contrato de Dados (Payload Canônico)

Todos os payloads de telemetria seguem o esquema abaixo. Não há campos específicos de "modo simulador" — todo dado mapeia para uma quantidade física ou derivada real.

### Estrutura completa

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
    "air_temp_c": 22.8,
    "leaf_temp_c": 21.6,
    "relative_humidity_pct": 78.4,
    "substrate_moisture_pct": 64.0,
    "vpd_kpa": 0.60,
    "dew_point_c": 18.9,
    "co2_ppm": 647.2,
    "light_klux": 14.5,
    "ppfd_umol_m2_s": 261.0,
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

### Campos principais

| Campo | Tipo | Descrição |
|-------|------|-----------|
| `schema_version` | string | Versão do esquema (fixo `1.0.0`) |
| `source` | string | Origem (`simulator`) |
| `scenario_id` | string | ID do cenário ativo |
| `device.device_id` | string | ID do dispositivo BioStick simulado |
| `device.zone_id` | string | ID da zona |
| `device.crop_profile` | string | Perfil de cultura (ex: `microgreens_sunflower`) |
| `device.rssi_dbm` | integer | Intensidade do sinal (dBm) |
| `device.battery_pct` | number | Nível de bateria (%) |
| `timestamp` | string | ISO-8601 UTC com milissegundos |
| `telemetry.air_temp_c` | number | Temperatura do ar (°C) |
| `telemetry.leaf_temp_c` | number | Temperatura foliar estimada (°C) |
| `telemetry.relative_humidity_pct` | number | Umidade relativa do ar (%) |
| `telemetry.substrate_moisture_pct` | number | Umidade do substrato (%) |
| `telemetry.vpd_kpa` | number | Déficit de pressão de vapor (kPa) |
| `telemetry.dew_point_c` | number | Ponto de orvalho (°C) |
| `telemetry.co2_ppm` | number | CO₂ (ppm) |
| `telemetry.light_klux` | number | Iluminância (klux) |
| `telemetry.ppfd_umol_m2_s` | number | Fluxo fotônico fotossintético (µmol/m²/s) |
| `telemetry.energy_wh` | number | Consumo de energia (Wh) |
| `actuators.ventilation_on` | boolean | Ventilação ligada |
| `actuators.irrigation_pump_on` | boolean | Bomba de irrigação ligada |
| `actuators.curtain_pct` | integer | Abertura da cortina (0-100) |
| `quality_flags.is_interpolated` | boolean | Dado interpolado |
| `quality_flags.sensor_fault` | string\|null | Tipo de falha do sensor, se houver |

---

## 7. Tópicos MQTT

| Direção | Tópico | Descrição |
|---------|--------|-----------|
| Simulador → Broker | `leaftix/{tenant_id}/{site_id}/{zone_id}/telemetry` | Telemetria canônica completa |
| Simulador → Broker | `leaftix/{tenant_id}/{site_id}/{zone_id}/status` | Heartbeat / status do nó |
| Broker → Simulador | `leaftix/{tenant_id}/{site_id}/{zone_id}/actuators/cmd` | Comando de atuador (GaiaOS / iOS) |
| Simulador → Broker | `leaftix/{tenant_id}/{site_id}/{zone_id}/actuators/ack` | Confirmação de execução do atuador |

**Valores padrão:** `tenant_id=leaftix`, `site_id=gaia-farm-01`, `zone_id` varia entre `zone-a` a `zone-e`.

---

## 8. Cenários Determinísticos

Os cenários são definidos em `src/scenarios.yaml` com `random_seed` fixo, garantindo reprodução idêntica entre execuções.

> 📖 **Documentação completa (inglês):** Veja o catálogo detalhado de todos os 47 cenários em [`docs/scenarios.md`](docs/scenarios.md), incluindo descrições, perfis de clima por região, eventos, falhas e instruções de execução.

### Listar cenários

```bash
curl http://localhost:8085/scenarios
```

### Catálogo mínimo

| ID | Descrição | Eventos / Falhas |
|----|-----------|------------------|
| `01_nominal_microgreens` | Ciclo dia/noite estável dentro da faixa ideal | Nenhum |
| `02_botrytis_fungal_window` | Queda térmica noturna, RH > 88%, VPD < 0.4 kPa | Mudança de clima + umidade forçada |
| `03_heatwave_vpd_spike` | Pico de luz e temperatura externa, VPD > 1.8 kPa | Mudança de clima + spike de luz |
| `04_sensor_stuck_freeze` | Umidade congelada em 62.4% por 45 min | Fault `sensor_stuck` |
| `05_sensor_spike_outlier` | Leitura absurda isolada (ex: 128.5°C) | Fault `sensor_spike` |
| `06_network_dropout_offline` | Nó offline por 20 minutos | Fault `network_dropout` |
| `07_actuator_ineffectiveness` | Ventilação comandada mas sem efeito físico | Fault `actuator_ineffective` |

### Rodar um cenário específico

```bash
# Via Docker Compose
docker-compose exec simulator python3 -c "
from main import LeaftixSimulator
sim = LeaftixSimulator(scenario_id='02_botrytis_fungal_window', time_scale=60, cycles=10)
sim.run()
"

# Ou alterar via API (simulador já rodando)
curl -X POST http://localhost:8085/control/scenario \
  -H "Content-Type: application/json" \
  -d '{"scenario_id": "03_heatwave_vpd_spike"}'
```

---

## 9. API de Controle

A API FastAPI expõe endpoints na porta `8085` para controle remoto durante testes de interface (QA / iOS).

### Endpoints

| Método | Caminho | Body | Descrição |
|--------|---------|------|-----------|
| `GET` | `/status` | — | Estado atual do simulador |
| `GET` | `/scenarios` | — | Lista de cenários disponíveis |
| `POST` | `/control/scenario` | `{"scenario_id": "..."}` | Troca o cenário ativo |
| `POST` | `/control/mode` | `{"mode": "local_rules"\|"gaiaos_controlled"}` | Modo de controle dos atuadores |
| `POST` | `/control/time_scale` | `{"time_scale": 60}` | Fator de aceleração do tempo |
| `POST` | `/control/fault` | `{"kind": "...", ...}` | Injeta uma falha manualmente |

### Exemplo: simular falha de atuador via API

```bash
curl -X POST http://localhost:8085/control/fault \
  -H "Content-Type: application/json" \
  -d '{
    "kind": "actuator_ineffective",
    "actuator": "ventilation",
    "start_t_min": 10,
    "end_t_min": 50
  }'
```

---

## 10. Injeção de Falhas

O módulo `src/fault_injector.py` permite simular falhas de hardware e rede para testar a resiliência do GaiaOS e do app iOS.

### Tipos de falha

| Tipo | Alvo | Efeito |
|------|------|--------|
| `sensor_stuck` | Sensor específico | Congela o valor em uma constante durante uma janela de tempo |
| `sensor_spike` | Sensor específico | Injeta um valor absurdo em um único ciclo |
| `network_dropout` | Nó inteiro | Para a publicação MQTT durante uma janela (dispositivo offline) |
| `actuator_ineffective` | Atuador específico | Comando é aceito mas o efeito físico é anulado |

Todas as falhas respeitam o `random_seed` do cenário e são aplicadas com base no tempo simulado (`t + N minutos`).

---

## 11. Estrutura do Projeto

```
/workspace
├── Dockerfile                      # Imagem Python do simulador
├── docker-compose.yml              # Orquestração Mosquitto + Simulador
├── mosquitto.conf                  # Configuração do broker MQTT
├── README.md                       # Esta documentação
└── src/
    ├── main.py                     # Orquestrador principal + loop de simulação
    ├── mqtt_manager.py             # Gerenciador MQTT (tópicos Leaftix)
    ├── canonical_payload.py        # Builder do payload BioStick/BioPulse
    ├── weather_provider.py         # Provedor de clima externo
    ├── scenario_runner.py          # Engine de cenários determinísticos
    ├── fault_injector.py           # Injeção de falhas
    ├── requirements.txt            # Dependências Python
    ├── zones_generator.py          # Fábrica de zonas (microgreens)
    ├── zones/
    │   └── zone.py                 # Modelo de zona com física agronômica
    ├── sensors/
    │   ├── substrate_moisture_sensor.py
    │   ├── thermometer_sensor.py
    │   ├── humidity_sensor.py
    │   ├── light_sensor.py
    │   ├── airquality_sensor.py
    │   └── energy_consume_sensor.py
    ├── actuators/
    │   ├── curtain_actuator.py
    │   ├── vent_actuator.py
    │   └── pump_actuator.py
    ├── factories/
    │   ├── sensor_factory.py
    │   └── actuator_factory.py
    ├── stategraph/
    │   ├── stategraph_builder.py   # Grafo LangGraph linear
    │   ├── state/state.py          # Estado com todas as variáveis agronômicas
    │   ├── state/build_initial_state.py
    │   ├── state/load_zones.py
    │   ├── connection/route_sensor_data.py
    │   ├── connection/subscribe_sensor_data.py
    │   └── nodes/
    │       ├── compute_circadian_cycle.py
    │       ├── compute_leaf_and_vpd.py
    │       ├── compute_dew_point.py
    │       ├── compute_ppfd.py
    │       ├── compute_substrate_moisture.py
    │       ├── apply_external_weather.py
    │       ├── apply_passive_diffusion.py
    │       ├── compute_new_temperature.py
    │       ├── compute_new_humidity.py
    │       ├── compute_energy_consume.py
    │       ├── vent_action.py
    │       ├── pump_action.py
    │       ├── curtain_action.py
    │       ├── actuate_vent.py
    │       ├── actuate_pump.py
    │       ├── on_light_data.py
    │       ├── on_air_quality_data.py
    │       ├── router_node.py
    │       └── log_error_node.py
    └── scenarios.yaml              # Catálogo de 7 cenários
```

---

## 12. Desenvolvimento e Contribuição

### 12.1 Clonar o repositório

```bash
git clone https://github.com/rondweb/SmartGreenhouse-IoT-Simulation.git
cd SmartGreenhouse-IoT-Simulation
```

### 12.2 Criar uma branch

```bash
git checkout -b feature/leaftix-adaptation
```

### 12.3 Fazer mudanças e testar

```bash
# Executar os testes de simulação (mock MQTT)
cd /workspace
PYTHONPATH=src python3 test_simulator.py

# Verificar importações
PYTHONPATH=src python3 -c "from zones_generator import create_zones; print('OK')"
```

### 12.4 Commit e Push

```bash
git add .
git commit -m "feat: adapt simulator to Leaftix GaiaOS specification"
git push origin feature/leaftix-adaptation
```

### 12.5 Abrir Pull Request

```bash
gh pr create --title "Adapt simulator to Leaftix GaiaOS specification" \
  --body "Implements canonical MQTT topics, agronomic physics model, deterministic scenarios, fault injection, time-warp, and Docker infrastructure."
```

---

## 📄 Licença

Este projeto é parte do ecossistema Leaftix — GaiaOS / BioPulse / BioStick.
