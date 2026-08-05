import json
import re
import urllib.parse

from aiohttp.client import ClientSession
from maubot import MessageEvent
from maubot.matrix import MaubotMatrixClient
from mautrix.types import ImageInfo
from mautrix.util.logging import TraceLogger

from handler_strategy import HandlerContext, HandlerStrategy


class YoutubeStrategy(HandlerStrategy):
    pattern: re.Pattern = re.compile(
        r"((?:https?:)?\/\/)?((?:www|m)\.)?((?:youtube\.com|youtu\.be))(\/(?:[\w\-]+\?v=|embed\/|v\/)?)([\w\-]+)(?:\S+)?"
    )
    config_key: str = "youtube.enabled"

    def __init__(self, ctx: HandlerContext) -> None:
        self.client: MaubotMatrixClient = ctx.client
        self.http: ClientSession = ctx.http
        self.config = ctx.config
        self.log: TraceLogger = ctx.log

    async def handle(self, evt: MessageEvent, url_tup: tuple[str, ...]) -> None:
        url = "".join(url_tup)
        video_id = await self._get_youtube_video_id(url)

        query_url = await self.generate_youtube_query_url(url)
        response = await self.http.get(query_url)
        if response.status != 200:
            self.log.warning(f"Unexpected status fetching video title {query_url}: {response.status}")
            return

        response_text = await response.read()
        data = json.loads(response_text.decode())

        if self.config["youtube.info"]:
            if self.config["youtube.invidious"]:
                invidious_url: str = f"https://redirect.invidious.io/watch?v={video_id}"
                await evt.reply(f"{data['title']}\n\nWanna use a libre frontend? {invidious_url}")
            else:
                await evt.reply(data["title"])

        if self.config["youtube.thumbnail"]:
            thumbnail_link = f"https://img.youtube.com/vi/{video_id}/hqdefault.jpg"

            response = await self.http.get(thumbnail_link)
            if response.status != 200:
                self.log.warning(f"Unexpected status fetching image {thumbnail_link}: {response.status}")
                return
            thumbnail = await response.read()
            filename = f"{video_id}.jpg"
            uri = await self.client.upload_media(thumbnail, mime_type="image/jpeg", filename=filename)
            await self.client.send_image(
                evt.room_id,
                url=uri,
                file_name=filename,
                info=ImageInfo(mimetype="image/jpeg"),
            )

    async def _get_youtube_video_id(self, url):
        if "youtu.be" in url:
            video_id = url.split("youtu.be/")[1]
        elif "/shorts/" in url:
            url = url.replace("shorts/", "watch?v=")
            video_id = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)["v"][0]
        else:
            video_id = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)["v"][0]
        return video_id.split("?", 1)[0]

    async def generate_youtube_query_url(self, url):
        params = {"format": "json", "url": url}
        query_url = "https://www.youtube.com/oembed"
        query_string = urllib.parse.urlencode(params)
        return f"{query_url}?{query_string}"


class InvidiousStrategy(YoutubeStrategy):
    _invidious_instances: list[str] = [
        "invidious.f5.si",
        "invidious.nerdvpn.de",
        "inv.nadeko.net",
        "invidious.tiekoetter.com",
        "inv.nadeko.ygg",
        "inv-ygg.nadeko.net",
        "yt.chocolatemoo53.com",
        "inv.zoomerville.com",
    ]
    _instances_str: str = "|".join(_invidious_instances)
    pattern = re.compile(
        rf"((?:https?:)?//)?((?:www|m)\.)?(?:redirect\.)?((?:invidious\.io|{_instances_str}))(\/(?:[\w\-]+\?v=|v\/)?)([\w\-]+)(\S+)"
    )
    config_key = "invidious.enabled"

    async def handle(self, evt: MessageEvent, url_tup: tuple[str, ...]) -> None:
        url = "".join(url_tup)
        video_id = await self._get_youtube_video_id(url)
        url = f"https://www.youtube.com/watch?v={video_id}"

        query_url = await self.generate_youtube_query_url(url)
        response = await self.http.get(query_url)
        if response.status != 200:
            self.log.warning(f"Unexpected status fetching video title {query_url}: {response.status}")
            return

        response_text = await response.read()
        data = json.loads(response_text.decode())

        if self.config["invidious.info"]:
            await evt.reply(data["title"])

        if self.config["invidious.thumbnail"]:
            thumbnail_link = f"https://img.youtube.com/vi/{video_id}/hqdefault.jpg"

            response = await self.http.get(thumbnail_link)
            if response.status != 200:
                self.log.warning(f"Unexpected status fetching image {thumbnail_link}: {response.status}")
                return
            thumbnail = await response.read()
            filename = f"{video_id}.jpg"
            uri = await self.client.upload_media(thumbnail, mime_type="image/jpeg", filename=filename)
            await self.client.send_image(
                evt.room_id,
                url=uri,
                file_name=filename,
                info=ImageInfo(mimetype="image/jpeg"),
            )
