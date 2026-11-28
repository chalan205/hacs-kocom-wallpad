"""Kocom 월패드 설정 흐름."""

from __future__ import annotations

import asyncio
import logging
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.core import callback
from homeassistant.helpers import config_validation as cv

from .const import DOMAIN, DEFAULT_TCP_PORT

_LOGGER = logging.getLogger(__name__)

CONNECT_TEST_TIMEOUT = 5.0


async def _async_can_connect(host: str, port: int) -> bool:
    """게이트웨이(EW11/ESP32)에 TCP 연결이 되는지 확인합니다."""
    try:
        _reader, writer = await asyncio.wait_for(
            asyncio.open_connection(host, port), timeout=CONNECT_TEST_TIMEOUT
        )
    except (OSError, asyncio.TimeoutError) as err:
        _LOGGER.debug("연결 테스트 실패 (%s:%s): %r", host, port, err)
        return False
    writer.close()
    try:
        await asyncio.wait_for(writer.wait_closed(), timeout=1.0)
    except Exception:  # noqa: BLE001 - 닫기 실패는 무시
        pass
    # 게이트웨이가 이전 세션을 정리할 시간을 줌 (동시 접속 1개 제한 장치 대비)
    await asyncio.sleep(0.5)
    return True


class KocomConfigFlow(ConfigFlow, domain=DOMAIN):
    """Kocom 설정 흐름을 처리합니다."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """사용자가 초기 설정을 입력할 때 호출됩니다."""
        errors: dict[str, str] = {}

        if user_input is not None:
            host = user_input["host"].strip()
            port = user_input["port"]
            # 중복 설정 방지
            await self.async_set_unique_id(host)
            self._abort_if_unique_id_configured()

            if await _async_can_connect(host, port):
                return self.async_create_entry(
                    title=host, data={"host": host, "port": port}
                )
            errors["base"] = "cannot_connect"

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required("host"): str,
                    vol.Required("port", default=DEFAULT_TCP_PORT): vol.All(
                        vol.Coerce(int), vol.Range(min=1, max=65535)
                    ),
                }
            ),
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        """옵션 흐름 핸들러를 반환합니다."""
        # HA 2024.11+ : config_entry 는 프레임워크가 자동으로 주입합니다.
        # (self.config_entry 에 직접 대입하면 HA 2025.12 부터 오류 발생)
        return KocomOptionsFlowHandler()


class KocomOptionsFlowHandler(OptionsFlow):
    """Kocom 옵션 흐름 핸들러."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """옵션 초기화 단계."""
        if user_input is not None:
            return self.async_create_entry(data=user_input)

        options = self.config_entry.options
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    # 부팅 시 기기 탐색 (0=비활성)
                    vol.Optional(
                        "scan_interval",
                        default=options.get("scan_interval", 0),
                    ): cv.positive_int,
                    # 고급 사용자를 위한 연결 타임아웃 설정
                    vol.Optional(
                        "connection_timeout",
                        default=options.get("connection_timeout", 10.0),
                    ): vol.All(vol.Coerce(float), vol.Range(min=1.0, max=60.0)),
                    # 하트비트 간격 설정 (0=비활성)
                    vol.Optional(
                        "heartbeat_interval",
                        default=options.get("heartbeat_interval", 5),
                    ): cv.positive_int,
                }
            ),
        )
