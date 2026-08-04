# coding = utf8
"""
核心处理阶段

调用 LLM 生成回复。
"""

import asyncio
import json
import re
from collections.abc import AsyncGenerator
from typing import TYPE_CHECKING

from qqbot.handler.event.event_result import MessageEventResult
from qqbot.handler.persona_commands import process_command
from qqbot.handler.pipeline.stage import Stage
from qqbot.llm_tools.entities import SearchResult
from qqbot.llm_tools.tools_config import ToolsConfig
from qqbot.platform.schemas.components import Music, Plain

if TYPE_CHECKING:
    from qqbot.handler.pipeline.context import PipelineContext
    from qqbot.handler.event.message_event import QqMessageEvent


class ProcessStage(Stage):
    """
    核心处理阶段

    负责：
    1. 处理命令
    2. 获取/创建会话
    3. 加载历史消息
    4. 调用 LLM
    5. 保存消息
    6. 检查压缩
    """

    async def initialize(self, ctx: "PipelineContext") -> None:
        self.ctx = ctx
        self.session_manager = ctx.session_manager
        self.message_store = ctx.message_store
        self.persona_manager = ctx.persona_manager
        self.long_term_memory = ctx.long_term_memory
        self.llm_manager = ctx.llm_manager
        self.memory_store = ctx.memory_store
        self.tool_manager = ctx.tool_manager
        self.skill_manager = ctx.skill_manager
        self._current_session_id = ""
        self._current_sender_id = ""
        self._pending_cards: list[str] = []
        self._pending_sources: list[SearchResult] = []

    def _extract_music_card(self, result: str) -> tuple[str, str | None]:
        """
        从工具返回中提取音乐卡片

        Args:
            result: 工具返回字符串

        Returns:
            (清理后的文本, 卡片 JSON 或 None)
        """
        pattern = r'\[MUSIC_CARD\](.*?)\[/MUSIC_CARD\]'
        match = re.search(pattern, result, re.DOTALL)

        if match:
            card_json = match.group(1)
            clean_text = re.sub(pattern, '', result, flags=re.DOTALL).strip()
            if self.ctx.config.debug_mode:
                print(f"[DEBUG] _extract_music_card 匹配成功，卡片长度: {len(card_json)}")
            return clean_text, card_json

        if self.ctx.config.debug_mode:
            print(f"[DEBUG] _extract_music_card 未匹配到卡片，result 前 200 字符: {result[:200]}")
        return result, None

    async def process(
        self,
        event: "QqMessageEvent",
    ) -> None | AsyncGenerator[None, None]:
        """处理事件"""
        if not event.is_wake:
            return

        self._current_session_id = event.session_id
        self._current_sender_id = event.sender_id

        # 1. 处理命令
        command_result = await process_command(
            content=event.message_str,
            session_type="group" if event.is_group else "private",
            session_id=event.session_id,
            persona_manager=self.persona_manager,
            session_manager=self.session_manager,
            llm_manager=self.llm_manager,
        )
        if command_result.is_command:
            event.set_result(MessageEventResult().message(command_result.message))
            yield
            return

        # 2. 获取或创建会话
        if event.is_group:
            conv = self.session_manager.get_or_create_group_session(event.group_id, event.sender_id)
        else:
            conv = self.session_manager.get_or_create_private_session(event.sender_id)

        # 3. 加载历史消息
        conv = self.session_manager.load_messages(conv)

        # 4. 记录长期记忆（群聊）
        self._record_long_term_memory(event, is_bot=False)

        # 5. 保存用户消息
        self._save_user_message(event, conv)

        # 6. 构建 LLM 消息
        from qqbot.memory import WorkingMemory

        enable_user_distinction = True
        if self.memory_store and hasattr(self.memory_store.config, 'enable_group_user_distinction'):
            enable_user_distinction = self.memory_store.config.enable_group_user_distinction

        working_memory = WorkingMemory(
            session_id=event.session_id,
            system_prompt=conv.system_prompt,
            messages=conv.to_llm_messages(keep_turns=self.ctx.config.rate_limit_count // 2),
            user_message=event.message_str,
            sender_id=event.sender_id if enable_user_distinction else "",
            enable_user_distinction=enable_user_distinction,
        )

        # 注入 Skill 内容
        if self.skill_manager:
            persona = self.persona_manager.get_group_persona(event.session_id) if event.is_group else self.persona_manager.get_private_persona(event.session_id)
            
            if persona:
                skill_names = persona.get_skills()
                if skill_names:
                    skills = self.skill_manager.get_skills_by_names(skill_names)
                else:
                    skills = self.skill_manager.list_skills()
            else:
                skills = self.skill_manager.list_skills()
            
            if skills:
                from qqbot.skills import build_skills_prompt
                skill_prompt = build_skills_prompt(skills)
                if skill_prompt:
                    working_memory.system_prompt = f"{working_memory.system_prompt}\n{skill_prompt}"
                    if self.ctx.config.debug_mode:
                        skill_names_debug = [s.metadata.name for s in skills]
                        print(f"[ProcessStage] 注入 Skills: {skill_names_debug}")

        if self.ctx.config.debug_mode and enable_user_distinction:
            print(
                f"[ProcessStage] 构建WorkingMemory, sender_id={event.sender_id}, enable_user_distinction={enable_user_distinction}\n"
                # f"[构建WorkingMemory] working_memory={working_memory}"
            )

        # 注入长期记忆（简单缓存）
        # if self.long_term_memory and event.is_group:
        #     long_term_context = self.long_term_memory.get_context(event.session_id)
        #     if long_term_context:
        #         working_memory.system_prompt += f"\n\n【群聊背景】以下是群里最近的对话记录：\n{long_term_context}\n"

        messages = working_memory.to_llm_messages()

        # 7. 调用 LLM（根据配置选择流式或普通输出）
        response_content, token_usage, is_streaming = await self._get_llm_response(messages)

        # 8. 保存助手回复
        # 注意：流式输出时没有 token 统计，使用 0 作为占位
        self._save_assistant_message(event, conv, response_content, is_streaming, token_usage)

        # 9. 记录长期记忆（机器人）
        self._record_bot_message(event, response_content)

        # 10. 后台执行压缩（不阻塞响应）
        task = asyncio.create_task(self._run_background_tasks(conv))

        # 11. 设置结果
        result_text = response_content
        if self.ctx.config.reply_prefix:
            result_text = self.ctx.config.reply_prefix + result_text

        result = MessageEventResult().message(result_text)
        result.is_streaming = is_streaming  # 标记是否为流式输出

        # 12. 添加待发送的卡片消息
        if self._pending_cards:
            debug = self.ctx.config.debug_mode
            if debug:
                print(f"[DEBUG] 准备发送 {len(self._pending_cards)} 个音乐卡片")
            for card_json in self._pending_cards:
                try:
                    card_data = json.loads(card_json)
                    music_component = Music(
                        jump_url=card_data.get("jump_url", ""),
                        song_title=card_data.get("song_title", ""),
                        singer=card_data.get("singer", ""),
                        img_url=card_data.get("img_url"),
                    )
                    cq_code = music_component.to_cq_code()
                    result.extra_message(cq_code)
                    if debug:
                        print(f"[DEBUG] 已添加卡片到 extra_messages: {cq_code}")
                except Exception as e:
                    if debug:
                        print(f"[DEBUG] 解析音乐卡片失败: {e}")
            self._pending_cards = []

        # 13. 添加搜索来源
        if self._pending_sources and ToolsConfig().show_search_sources:
            seen_urls = set()
            sources_text = "\n\n---\n📖 参考来源："
            for source in self._pending_sources:
                clean_url = source.url.strip().replace("\n", "").replace("•", "")
                if clean_url and clean_url not in seen_urls:
                    seen_urls.add(clean_url)
                    sources_text += f"\n• {source.title}\n  {clean_url}"
            result.chain[0] = Plain(text=result.get_text() + sources_text)
            if self.ctx.config.debug_mode:
                print(f"[DEBUG] 添加了 {len(seen_urls)} 个搜索来源")
        self._pending_sources = []

        event.set_result(result)

        yield

    def _save_user_message(self, event: "QqMessageEvent", conv) -> None:
        """保存用户消息"""
        from qqbot.memory import TokenCounter

        token_counter = TokenCounter()

        # 处理图片消息
        content = event.message_str
        if event.has_images:
            image_info = "\n".join([f"[图片: {url}]" for url in event.images])
            content = f"{image_info}\n{content}" if content else image_info

        if event.is_group:
            self.message_store.add_group_message(
                session_id=conv.session_id,
                group_id=event.group_id,
                role="user",
                content=content,
                user_id=event.sender_id,
                sender_name=event.sender_name,
                token_count=token_counter.count_text(conv.summary + conv.system_prompt + content),
                persona_id=conv.persona_id,
            )
        else:
            self.message_store.add_private_message(
                session_id=conv.session_id,
                user_id=event.sender_id,
                role="user",
                content=content,
                token_count=token_counter.count_text(conv.summary + conv.system_prompt + content),
                persona_id=conv.persona_id,
            )

    async def _get_llm_response(self, messages: list) -> tuple[str, int, bool]:
        """
        获取 LLM 响应

        根据配置选择使用流式输出或普通输出。
        支持工具调用循环。

        流式输出不记录token数
        Args:
            messages: 发送给 LLM 的消息列表

        Returns:
            tuple[str, int, bool]: (响应文本, 消耗token数, 是否为流式输出)
        """
        provider = self.llm_manager.get_provider()
        debug = self.ctx.config.debug_mode

        tools = None
        if self.tool_manager and self.tool_manager.has_tools():
            tools = self.tool_manager.get_openai_tools()
            if debug:
                print(f"[DEBUG] 可用工具: {[t['function']['name'] for t in tools]}")
        else:
            if debug:
                print("[DEBUG] 没有可用工具")

        if self.ctx.config.segmented_output:
            full_content = ""
            async for chunk in provider.chat_stream(messages=messages):
                if chunk.content:
                    full_content += chunk.content
            return full_content, 0, True

        response = await provider.chat(messages=messages, tools=tools)

        if debug and response.has_tool_calls():
            print(f"[DEBUG] LLM 调用工具: {[tc.function['name'] for tc in response.tool_calls]}")

        max_tool_iterations = 5
        iteration = 0

        while response.has_tool_calls() and iteration < max_tool_iterations:
            iteration += 1

            messages.append(
                {
                    "role": "assistant",
                    "content": response.content,
                    "tool_calls": [tc.to_dict() for tc in response.tool_calls],
                }
            )

            for tool_call in response.tool_calls:
                import json

                arguments = json.loads(tool_call.function["arguments"])
                if debug:
                    print(f"[arguments]: {arguments}")

                context = {"_session_id": self._current_session_id}

                if self.memory_store and hasattr(self.memory_store.config, 'enable_group_user_distinction'):
                    if self.memory_store.config.enable_group_user_distinction:
                        context["_user_id"] = self._current_sender_id

                if self.ctx.config.debug_mode:
                    context["_debug_mode"] = True

                result_text, search_sources = await self.tool_manager.execute_tool(
                    name=tool_call.function["name"],
                    arguments=arguments,
                    context=context,
                )

                if search_sources:
                    self._pending_sources.extend(search_sources)
                    if debug:
                        print(
                            f"[DEBUG] 收集到 {len(search_sources)} 个搜索来源，当前共 {len(self._pending_sources)} 个"
                        )

                if debug:
                    print(f"[DEBUG] 工具 {tool_call.function['name']} 返回: {result_text[:-1]}...")

                clean_result, card_json = self._extract_music_card(result_text)

                if card_json:
                    self._pending_cards.append(card_json)
                    result_text = clean_result
                    if debug:
                        print(f"[DEBUG] 提取到音乐卡片，已添加到待发送队列，当前队列长度: {len(self._pending_cards)}")

                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "content": result_text,
                    }
                )

            response = await provider.chat(messages=messages, tools=tools)

        return response.content, response.usage.total_tokens if response.usage else 0, False

    def _save_assistant_message(
        self,
        event: "QqMessageEvent",
        conv,
        content: str,
        is_streaming: bool = False,
        token_usage: int = 0,
    ) -> None:
        """
        保存助手回复

        Args:
            event: 消息事件
            conv: 会话对象
            content: 回复内容
            is_streaming: 是否为流式输出
        """
        # 流式输出时没有 token 统计，使用 0 作为占位
        token_count = token_usage if not is_streaming else 0

        if event.is_group:
            self.message_store.add_group_message(
                session_id=conv.session_id,
                group_id=event.group_id,
                role="assistant",
                content=content,
                token_count=token_count,
                persona_id=conv.persona_id,
            )
        else:
            self.message_store.add_private_message(
                session_id=conv.session_id,
                user_id=event.sender_id,
                role="assistant",
                content=content,
                token_count=token_count,
                persona_id=conv.persona_id,
            )

    def _record_long_term_memory(self, event: "QqMessageEvent", is_bot: bool) -> None:
        """记录长期记忆"""
        if self.long_term_memory and event.is_group:
            self.long_term_memory.record_message(
                session_id=event.session_id,
                sender_name=event.sender_name if not is_bot else "机器人",
                content=(
                    event.message_str if not is_bot else event.get_result().get_text() if event.has_result() else ""
                ),
                is_bot=is_bot,
            )

    def _record_bot_message(self, event: "QqMessageEvent", content: str) -> None:
        """记录机器人消息到长期记忆"""
        if self.long_term_memory and event.is_group:
            self.long_term_memory.record_message(
                session_id=event.session_id,
                sender_name="机器人",
                content=content,
                is_bot=True,
            )

    async def _run_background_tasks(self, conv) -> None:
        """后台执行压缩任务"""
        try:
            conv = self.session_manager.load_messages(conv, is_compress=True)
            await self.session_manager.check_and_compress(conv)
        except Exception as e:
            import traceback

            print(f"[ProcessStage] [WARNING] 后台任务执行失败: {e}")
            traceback.print_exc()
