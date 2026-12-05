// 키를 누른 시각/뗀 시각을 기록한다 (performance.now(), ms 단위).
// 31개 특징으로 바꾸는 계산은 서버(common/features.py)에서 학습 때와 같은 함수로 한다.
// 입력 언어 전환 키(英数·かな·한/영 등)와 수정 키는 리듬과 관계없으므로 기록하지 않는다.
const IGNORED_KEYS = new Set(["Eisu", "KanaMode", "KanjiMode", "Alphanumeric", "HangulMode", "HanjaMode",
  "Lang1", "Lang2", "CapsLock", "Meta", "Alt", "Control", "Fn", "Unidentified", "Tab"]);

class KeystrokeRecorder {
  constructor(input, { onComplete, onError, onProgress } = {}) {
    this.input = input;
    this.onComplete = onComplete || (() => {});
    this.onError = onError || (() => {});
    this.onProgress = onProgress || (() => {});
    this.reset();
    input.setAttribute("autocomplete", "off");
    input.setAttribute("autocorrect", "off");
    input.setAttribute("autocapitalize", "off");
    input.setAttribute("spellcheck", "false");
    input.addEventListener("keydown", (e) => this.down(e));
    input.addEventListener("keyup", (e) => this.up(e));
    input.addEventListener("paste", (e) => { e.preventDefault(); this.fail("붙여넣기는 사용할 수 없습니다. 직접 입력해 주세요."); });
    input.addEventListener("compositionstart", () => this.fail("한/영 키(일본어 키보드는 英数 키)로 영어 입력으로 바꾼 뒤 다시 입력해 주세요."));
  }

  reset() {
    this.events = [];
    this.pending = {};
    this.input.value = "";
  }

  fail(msg) {
    this.reset();
    this.onError(msg);
  }

  down(e) {
    if (e.repeat) { e.preventDefault(); return; }
    if (IGNORED_KEYS.has(e.key)) return;
    if (e.isComposing || e.key === "Process" || /[ㄱ-ㅎㅏ-ㅣ가-힣]/.test(e.key)) {
      e.preventDefault();
      return this.fail("한/영 키(일본어 키보드는 英数 키)로 영어 입력으로 바꾼 뒤 다시 입력해 주세요.");
    }
    if (e.key === "Backspace" || e.key === "Delete") {
      e.preventDefault();
      return this.fail("오타가 있으면 처음부터 다시 입력합니다.");
    }
    if (e.key === "Enter") e.preventDefault();
    const ev = { key: e.key, code: e.code, down: performance.now(), up: null };
    this.events.push(ev);
    this.pending[e.code] = ev;
    this.onProgress(this.input.value.length + (e.key.length === 1 ? 1 : 0));
  }

  up(e) {
    const ev = this.pending[e.code];
    if (!ev) return;
    ev.up = performance.now();
    delete this.pending[e.code];
    if (ev.key === "Enter") {
      const typed = this.input.value;
      const events = this.events.filter((x) => x.up !== null).map(({ key, down, up }) => ({ key, down, up }));
      this.reset();
      this.onComplete(events, typed);
    }
  }
}

async function postJSON(url, body) {
  const r = await fetch(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  const data = await r.json().catch(() => ({ ok: false, error: "서버 응답을 읽을 수 없습니다." }));
  return data;
}
