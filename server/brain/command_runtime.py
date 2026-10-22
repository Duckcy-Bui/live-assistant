"""Thực thi lệnh đã chốt trong máy; lời xác nhận đi qua Speaker và sổ TTS chung."""
import asyncio
import re


class CommandRuntime:
    async def _change_profile(self, profile_id, *, by):
        profile = self.catalog.get(profile_id)
        changed = profile.id != self.profile.id
        if changed:
            await self.memory.cancel('profile')
            await self.observer.reset('profile', disable=True)
        epoch = self.voice.set_stt_prompt(profile.initial_prompt)
        self.profile = profile
        self.epochs[epoch] = profile
        if changed:
            self.next_heavy = False
        await self.ctx.send({'type': 'profile', 'id': profile.id, 'name': profile.name, 'by': by})
        return epoch

    async def _control_text(self, ev, reply):
        await self.ctx.send({'type': 'notice', 'level': 'info', 'code': 'voice_command', 'message': reply})
        if self.ctx.active:
            self.voice.finish_control(ev['turn'])
        self.costs.touch(ev['turn'])
        self.costs.turns[ev['turn']]['completed'] = True
        await self._send_cost(ev['turn'])

    async def _control_reply(self, ev, reply, *, speak=True, wait_for_frame=False):
        # L-47: hết tiền vẫn cho Speaker thử giọng 0đ. Request TTS trả tiền
        # phải qua reserve như thường; không chặn toàn bộ local_reply ở đây.
        if not speak or not self.ctx.active:
            if wait_for_frame and self.ctx.active:
                self.control_task = asyncio.create_task(self._frame_control_text(ev))
            else:
                await self._control_text(ev, reply)
            if self.engine.budget.snapshot()['blocked']:
                await self._send_cost()
            return
        # Controls không vào context model hoặc nguồn tìm câu trả lời để phát lại.
        ev = {**ev, 'profile_epoch': None}
        self.history.append({'turn': ev['turn'], 'role': 'user', 'text': ev['text'],
                             'profile': self.profile.id, 'kind': 'control'})
        self.history = self.history[-40:]
        d = self._start(ev, speculative=False, heavy=False, local_reply=reply,
                        wait_for_frame=wait_for_frame)
        await self._promote(d, ev)

    async def _frame_control_text(self, ev):
        # Hết tiền TTS vẫn có thể tiếp tục nguồn nhìn đã được phép; không giữ khóa khi chờ ACK.
        try:
            frame = await asyncio.wait_for(self.ctx.request_frame('user_spoke',
                timeout=self.policy.max_frame_age_ms / 1000), self.policy.max_frame_age_ms / 1000)
        except TimeoutError:
            frame = None
        if self.ctx.active:
            await self._control_text(ev, 'Đã tiếp tục nhìn cửa sổ đang chia sẻ.'
                if frame is not None and self._frame() is not None else 'Đang chờ hình mới.')

    async def _command(self, ev, command):
        """True đã xử lý control; False tiếp tục một câu hỏi nội dung duy nhất."""
        action = command.action
        if action.startswith('memory_'):
            await self.memory.voice_command(ev, action)
            return True
        if action == 'deep_content':
            ev['_heavy'] = True
            return False
        await self._cancel('voice_command')
        if action == 'profile_content':
            epoch = await self._change_profile(command.target, by='voice')
            ev.update(text=command.content, profile_epoch=epoch, _heavy=True)
            return False
        reply, speak, wait_frame = command.reply, command.speak, False
        if action == 'profile':
            same = self.profile.id == command.target
            await self._change_profile(command.target, by='voice')
            reply = (f'Bạn đang dùng hồ sơ {self.profile.name}.' if same else
                     f'Đã chuyển sang hồ sơ {self.profile.name}.')
        elif action == 'deep_next':
            if self.engine.budget.snapshot()['blocked']:
                reply = 'Đã tới giới hạn tiền API. Chưa thể nghĩ kỹ cho câu hỏi mới.'
            else:
                self.next_heavy = True
                reply = ('Câu hỏi tiếp theo vẫn dùng Haiku. Sonnet đang tạm ngừng.'
                         if self.engine.policy.heavy_model.startswith('claude-haiku-')
                         else 'Tôi sẽ nghĩ kỹ cho câu hỏi tiếp theo.')
        elif action == 'pause_listen':
            await self.ctx.set_controls(listen='paused', by='voice')
            reply = ('Đã tạm dừng nghe. Bật lại bằng nút hoặc phím tắt.'
                     if self.ctx.controls.get('listen') == 'paused' else 'Chưa tạm dừng được nghe.')
            # Chữ xác nhận không phải đợi TTS.
            await self.ctx.send({'type': 'notice', 'level': 'info', 'code': 'voice_command', 'message': reply})
        elif action == 'resume_listen':
            reply = ('Tôi vẫn đang nghe bạn.' if self.ctx.controls.get('listen') == 'on'
                     else 'Bật nghe lại bằng nút hoặc phím tắt.')
        elif action in {'pause_vision', 'pause_vision_clarify'}:
            await self.ctx.set_controls(vision='paused', by='voice')
            listening = self.ctx.controls.get('listen') == 'on'
            reply = ('Đã tạm dừng nhìn.' + (' Tôi vẫn nghe bạn.' if listening else '')
                     if self.ctx.controls.get('vision') == 'paused' else 'Chưa tạm dừng được nhìn.')
            if action == 'pause_vision_clarify':
                reply += ' ' + command.reply
            speak = listening
        elif action == 'resume_vision':
            if not (self.ctx.sharing or {}).get('active'):
                reply = 'Bạn hãy chọn cửa sổ để chia sẻ lại.'
            else:
                await self.ctx.set_controls(vision='on', by='voice')
                wait_frame = self.ctx.controls.get('vision') == 'on'
                reply = 'Đang chờ hình mới.' if wait_frame else 'Chưa tiếp tục nhìn được.'
        elif action in {'repeat', 'repeat_last'}:
            rows = [r for r in self.history if r['profile'] == self.profile.id and
                    r['role'] == 'assistant' and r.get('kind') != 'control' and r['text']]
            reply = rows[-1]['text'] if rows else 'Chưa có câu trả lời đã đọc để nhắc lại.'
            if rows and action == 'repeat_last':
                reply = re.split(r'(?<=[.!?…])\s+', reply.strip())[-1]
        elif action in {'interrupt', 'short_stop'}:
            was_speaking = self.playback_at_start == ((ev.get('turn'), ev.get('utt_id')), True)
            if action == 'short_stop' and not was_speaking:
                reply, speak = 'Bạn muốn hủy câu trả lời hay dừng phiên?', True
            else:
                reply, speak = 'Đã hủy câu trả lời.', False
        elif action == 'stop_session':
            self.next_heavy = False
            await self.ctx.stop_session(by='voice')
            reply = ('Đã dừng phiên. Bấm Bắt đầu để mở lại.' if not self.ctx.active
                     else 'Chưa dừng được phiên. Hãy dùng nút Dừng phiên.')
            speak = False
        await self._control_reply(ev, reply, speak=speak, wait_for_frame=wait_frame)
        return True
