# Changelog

## [2.4.8] - 2026-12-03 (fork: chalan205)

### 난방 끄기 실제 동작 수정 🔥
- **꺼짐 값 수정:** KHN-893NA 월패드는 난방 꺼짐을 `0x01`(켜짐 `0x11`)로 표현합니다. 기존 코드는 `0x00`을 보내 조절기는 ACK 하지만 실제 난방은 꺼지지 않았습니다. 이제 기본값 `0x01`을 쓰고, 월패드의 실제 상태 보고 패킷(ACK 제외)에서 이 집의 꺼짐 값을 학습해 그대로 사용합니다.

### 조용한 단지 대응
- **불필요한 재연결 제거:** 60초간 수신이 없으면 재연결하던 것을 10분으로 완화했습니다.
- **"사용 불가" 오표시 제거:** 120초간 수신이 없으면 기기를 사용 불가로 표시하던 것을 30분으로 늘렸습니다.

## [2.4.7] - 2026-12-03 (fork: chalan205)

### 난방 끄기 수정 🔥
- **난방 끄기/켜기/외출 패킷에 설정 온도 포함:** 기존에는 온도 자리를 0으로 보내 일부 월패드에서 HA 상태만 꺼짐으로 바뀌고 실제 난방은 계속 도는 문제가 있었습니다. 이제 프로토콜 문서(`kocom_rs485_commands.csv`)와 동일하게 현재 설정 온도를 함께 보냅니다. (예: 끄기 24℃ → `AA5530BC00360001000000001800000000003B0D0D`)

## [2.4.6] - 2026-12-03 (fork: chalan205)

### HA 2026.12 호환성 긴급 수정 🚑
- **통합 시작 실패 수정:** HA 2026.12 에서 `RestoreStateData.last_states` 가 제거되어 `AttributeError: 'RestoreStateData' object has no attribute 'last_states'` 로 통합이 시작되지 않고 모든 기기가 "사용 불가" 가 되던 문제를 고쳤습니다. 새 공개 API `async_get_stored_state()` 를 쓰고, 구버전 HA 에서는 기존 방식으로 동작합니다.
- **복원 실패 격리:** 재시작 전 상태 복원에 실패해도 경고만 남기고 통합은 정상 시작되도록 했습니다.

## [2.4.5] - 2026-11-29 (fork: chalan205)

### Home Assistant 2025.12+ 호환성 수정 🛠️
- **옵션 화면 오류 수정:** `OptionsFlow` 에서 `self.config_entry` 에 직접 대입하던 방식(HA 2025.12 부터 차단됨)을 제거했습니다. 이제 통합 카드의 "구성(옵션)" 버튼이 정상 동작합니다.
- **옵션 화면 번역 추가:** 옵션 항목(기기 탐색, 연결 타임아웃, 하트비트 간격)에 한/영 설명을 추가했습니다.
- **설정 시 연결 테스트:** 통합 추가 시 게이트웨이(EW11/ESP32)에 TCP 연결이 되는지 먼저 확인하고, 실패하면 "연결할 수 없습니다" 오류를 보여줍니다. 포트 범위(1~65535)도 검사합니다.
- **import 안정성:** 송신 큐 아이템의 `Future` 를 모듈 import 시점이 아닌 생성 시점에 만들도록 바꿔, 이벤트 루프 밖에서 모듈을 불러올 때 `RuntimeError` 가 날 가능성을 없앴습니다.
- **API 정리:** `FlowResult` → `ConfigFlowResult`, `DeviceInfo` import 경로를 `device_registry` 로 변경, 제거된 climate 호환 속성 삭제.
- **문서:** README 의 잘못된 저장소 주소(`wknight1/kocom-wallpad`) 수정, 최소 HA 버전을 2024.12.0 으로 명시.

## [2.4.4] - 2026-02-21

### Critical Stability & Performance Fixes 🛡️
- **Zombie Connection Annihilation:** Implemented a forceful socket reset in the reconnection logic. Previously, the system could enter a 14-hour "infinite loop" of inactivity warnings because it skipped reconnection if the socket *appeared* connected. Now, it unconditionally closes and re-opens the connection upon detecting a timeout.
- **Advanced Keepalive Strategy:** Enabled OS-level TCP Keepalive with conservative parameters (120s idle, 30s interval, 5 retries). This allows the system to detect dead connections (e.g., router reboot, cable pull) at the kernel level without sending application data that could cause RS485 bus noise or beeping.
- **Reconnection Storm Prevention:** Added "debounce" logic to the reconnection handler. If multiple components (read loop, heartbeat loop) request a reconnection simultaneously, only the first request proceeds, preventing unnecessary connection cycling.

### Memory Optimization 🧠
- **Circular Reference Fix:** Resolved a potential memory leak by explicitly breaking the reference cycle between `Gateway` and `Controller` during shutdown (`async_stop`).
- **Resource Cleanup:** Enhanced the `close()` methods in `Controller` and `Gateway` to ensure all buffers and task references are cleared immediately upon unloading the integration.

## [2.4.3] - 2026-02-04

### Critical Stability Fixes 🛡️
- **Proactive Reconnection:** Implemented aggressive reconnection logic that triggers if no data is received from the wallpad for 60 seconds. This effectively solves the "Zombie Connection" issue where the system remains technically connected but unresponsive.
- **Gas Valve Heartbeat Fixed:** Corrected the command generation for Gas Valve. The 15-second heartbeat (Query) now correctly sends valid RS485 packets, ensuring the connection stays alive and is verified even during idle periods.

### Documentation 📚
- **EW11 Optimization Guide:** Updated `README.md` with the latest recommended settings for EW11 (Max Accept=1, Gap Time=50ms, etc.) to match the new stability logic.

## [2.4.2] - 2026-02-01

### Critical Safety Fixes 🛡️
- **Passive Query Enforcement:** All device queries (Thermostat, AC, Ventilation, Light, Gas) now send zeroed payloads (`00...`). This prevents unintended state changes (e.g., setting thermostat to 40°C or turning on lights) during discovery or reconnection.
- **Gas Valve Stability:** Removed hardcoded `0x02` command for Gas Valve. It now correctly uses `0x00` for queries and closing, fixing the issue where the gas controller would power cycle or reset.

### Improvements 🚀
- **Enhanced Logging:** Logs now include human-readable interpretations of sent packets (e.g., `Type=THERMOSTAT, ... (Mode=HEAT, Set=24C)`), making troubleshooting much easier.

## [2.4.1] - 2025-05-15
... (Previous versions)