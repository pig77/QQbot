# coding = utf8
import json
import random

import httpx

from qqbot.llm_tools.base import BaseTool, ToolDefinition, ToolParameter
from qqbot.llm_tools.entities import ToolResult


class QQMusicTool(BaseTool):
    """
    让 LLM 搜索、分享或推荐 QQ 音乐歌曲的工具
    """

    def _build_music_card(self, song_title: str, singer: str, song_mid: str, preview_url: str = None) -> str:
        """
        构建 QQ 音乐卡片参数

        Args:
            song_title: 歌曲名
            singer: 歌手名
            song_mid: 歌曲 mid
            preview_url: 封面图片 URL（可选）

        Returns:
            卡片参数 JSON 字符串
        """
        jump_url = f"https://i.y.qq.com/v8/playsong.html?platform=11&appshare=android_qq&appversion=20030008&songmid={song_mid}&type=0&appsongtype=1&_wv=1&source=qq&ADTAG=qfshare"

        if not preview_url:
            preview_url = "https://pic.ugcimg.cn/2cc288557b0d5934b11e2399985b9cef/jpg1"

        card_data = {
            "jump_url": jump_url,
            "song_title": song_title,
            "singer": singer,
            "img_url": preview_url,
        }

        return json.dumps(card_data, ensure_ascii=False, separators=(',', ':'))

    @property
    def definition(self) -> ToolDefinition:
        return ToolDefinition(
            name="share_qq_music",
            description="搜索并分享QQ音乐歌曲。支持指定歌名、歌手，或随机推荐一首歌。",
            parameters=[
                ToolParameter(
                    name="song_name",
                    type="string",
                    description="歌曲名称（可选）。",
                    required=False,
                ),
                ToolParameter(
                    name="singer",
                    type="string",
                    description="歌手姓名（可选）。",
                    required=False,
                ),
                ToolParameter(
                    name="is_random",
                    type="boolean",
                    description="是否开启随机推荐模式。如果为 True，将从结果中随机挑一首。",
                    default=False,
                    required=False,
                ),
            ],
        )

    async def execute(
        self,
        song_name: str = None,
        singer: str = None,
        is_random: bool = False,
        **kwargs,
    ) -> ToolResult:
        """只接受歌名、歌手和随机推荐开关，无需读取运行时身份。"""
        search_parts = []
        if singer:
            search_parts.append(singer)
        if song_name:
            search_parts.append(song_name)

        if not search_parts and is_random:
            search_keyword = random.choice(["热歌榜", "流行", "孙燕姿", "经典", "治愈", "日语", "英语", "粤语"])
        else:
            search_keyword = " ".join(search_parts)

        try:
            url = "https://u.y.qq.com/cgi-bin/musicu.fcg"
            data = {
                "comm": {
                    "ct": "6",
                    "cv": "0",
                    "format": "json",
                    "inCharset": "utf-8",
                    "outCharset": "utf-8",
                    "notice": "0",
                    "platform": "h5",
                    "needNewCode": "1",
                    "uin": "0",
                },
                "req_1": {
                    "module": "music.search.SearchCgiService",
                    "method": "DoSearchForQQMusicDesktop",
                    "param": {"query": search_keyword, "page_num": 1, "num_per_page": 20, "search_type": 0},
                },
            }

            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            }

            params = {"format": "json", "data": json.dumps(data, ensure_ascii=False)}

            async with httpx.AsyncClient() as client:
                response = await client.get(url, params=params, headers=headers, timeout=10.0)
                response.raise_for_status()
                result = response.json()

                # 只有服务成功返回空列表才能判断没有匹配歌曲。
                if result.get("code", 0) or result["req_1"].get("code", 0):
                    return ToolResult("点歌服务暂时不可用。", status="失败")
                song_list = result["req_1"]["data"]["body"]["song"]["list"]
                if not isinstance(song_list, list):
                    return ToolResult("点歌服务返回的数据不完整。", status="失败")
                if not song_list:
                    return ToolResult(f"抱歉，没有找到关于 '{search_keyword}' 的歌曲。", status="无结果")

                selected_song = random.choice(song_list) if is_random else song_list[0]

                song_mid = selected_song.get('mid')
                song_title = selected_song.get('name')
                if not song_mid or not song_title:
                    return ToolResult("缺少歌曲编号或名称，无法生成卡片。", status="失败")
                singers = selected_song.get('singer', [])
                singer_names = [s.get('name', '') for s in singers]
                actual_singer = ' / '.join(singer_names) if singer_names else '未知歌手'
                album_name = selected_song.get('album', {}).get('name', '')
                preview_url = selected_song.get('album', {}).get('pmid', None)
                if preview_url:
                    preview_url = f"https://y.qq.com/music/photo_new/T002R300x300M000{preview_url}.jpg"

                card_json = self._build_music_card(song_title, actual_singer, song_mid, preview_url)

                result_prefix = "🎲 随机推荐：" if is_random else "🎵 已找到歌曲："
                text_info = (
                    f"{result_prefix}\n" f"歌名：{song_title}\n" f"歌手：{actual_singer}\n" f"专辑：{album_name}"
                )

                return ToolResult(f"[MUSIC_CARD]{card_json}[/MUSIC_CARD]\n{text_info}", summary="找到歌曲并生成卡片")

        except Exception:
            return ToolResult("点歌服务暂时不可用。", status="失败")
