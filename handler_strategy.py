from abc import ABC, abstractmethod
import re

from aiohttp.client import ClientSession
from attr import dataclass
from maubot import MessageEvent
from maubot.matrix import MaubotMatrixClient
from mautrix.util.config import BaseProxyConfig
from mautrix.util.logging import TraceLogger


@dataclass
class HandlerContext:
    client: MaubotMatrixClient
    http: ClientSession
    config: BaseProxyConfig
    log: TraceLogger


class HandlerStrategy(ABC):
    pattern: re.Pattern
    config_key: str

    @abstractmethod
    async def handle(self, evt: MessageEvent, url_tup: tuple[str, ...]) -> None: ...
