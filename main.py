from typing import Type

from maubot import MessageEvent, Plugin
from maubot.handlers import event
from mautrix.types import EventType, MessageType
from mautrix.util.config import BaseProxyConfig, ConfigUpdateHelper

from handlers import InvidiousStrategy, YoutubeStrategy
from handler_strategy import HandlerContext


class Config(BaseProxyConfig):
    def do_update(self, helper: ConfigUpdateHelper) -> None:
        for prefix in ["reddit", "tiktok", "invidious", "youtube"]:
            suffixes: list[str] = [
                "enabled",
                "info",
                "image",
                "video",
                "thumbnail",
            ]
            if prefix == "youtube":
                suffixes.append("invidious")
            for suffix in suffixes:
                helper.copy(f"{prefix}.{suffix}")

        helper.copy("respond_to_notice")


class SocialMediaDownloadPlugin(Plugin):
    async def start(self) -> None:
        assert self.config is not None
        ctx = HandlerContext(client=self.client, http=self.http, config=self.config, log=self.log)
        self.config.load_and_update()
        self.handlers = [YoutubeStrategy(ctx), InvidiousStrategy(ctx)]

    @classmethod
    def get_config_class(cls) -> Type[BaseProxyConfig]:
        return Config

    @event.on(EventType.ROOM_MESSAGE)
    async def on_message(self, evt: MessageEvent) -> None:
        assert self.config is not None
        if (
            evt.content.msgtype != MessageType.TEXT
            and not (self.config["respond_to_notice"] and evt.content.msgtype == MessageType.NOTICE)
            or evt.content.body.startswith("!")
        ):
            return

        for handler in self.handlers:
            if not self.config[handler.config_key]:
                continue

            for url_tup in handler.pattern.findall(evt.content.body):
                await evt.mark_read()
                print(f"{url_tup=}")
                await handler.handle(evt, url_tup)
