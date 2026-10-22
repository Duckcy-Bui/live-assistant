// Repro offline soak3. Exit 1 = lỗi phiên mới không phát; không phải nghiệm thu đạt.
import { Player } from '../web/player.js';
const sources = [], events = [], timers = [];
globalThis.AudioContext = class { currentTime = 0; state = 'running'; destination = {}; };
globalThis.GainNode = class { connect() {} };
globalThis.AudioBuffer = class {
  constructor({ length, sampleRate }) { this.duration = length / sampleRate; this.samples = new Float32Array(length); }
  getChannelData() { return this.samples; }
};
globalThis.AudioBufferSourceNode = class {
  constructor() { sources.push(this); } connect() {} start() {} stop() {}
};
globalThis.setTimeout = (fn) => { timers.push(fn); return 1; };
const player = new Player({ tatTieng: true, baoTrangThai: (msg) => events.push(msg) });
function audio(turn) {
  player.batDauCau(turn, 0, 24000);
  player.goi({ turn, seg: 0, rate: 24000, pcm: new Int16Array(24000) });
  player.ketThucCau(turn, 0);
}
audio(39);
player.ctx.currentTime = 0.02; timers.splice(0).forEach((fn) => fn());
player.ctx.currentTime = 1.02; sources[0].onended();
player.dung(); // app.js gọi khi mất WS; welcome phiên mới chưa reset Player.
const before = sources.length;
audio(1);
const result = { mode: 'offline-real-Player-mocked-WebAudio', old_turn: 39, new_turn: 1,
  stopped_through: player.daDungDen, old_ack: events.filter((x) => x.turn === 39).map((x) => x.state),
  new_sources: sources.length - before, new_ack: events.filter((x) => x.turn === 1).map((x) => x.state),
  accepted: sources.length > before };
console.log(JSON.stringify(result, null, 2));
process.exitCode = result.accepted ? 0 : 1;
