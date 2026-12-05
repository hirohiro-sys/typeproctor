// 발표 자료 생성 스크립트 (pptxgenjs). 수치는 results/metrics.json 에서 읽는다.
const pptxgen = require("pptxgenjs");
const fs = require("fs");
const path = require("path");
const { applyTheme } = require(process.env.PPTX_SKILL + "/scripts/apply_theme.js");

const ROOT = path.resolve(__dirname, "..");
const R = JSON.parse(fs.readFileSync(path.join(ROOT, "results/metrics.json"), "utf8"));
const RH = JSON.parse(fs.readFileSync(path.join(ROOT, "results/slide_rhythm.json"), "utf8"));
const BE = JSON.parse(fs.readFileSync(path.join(ROOT, "results/browser_eval_summary.json"), "utf8"));
const img = (p) => path.join(ROOT, p);
const pct = (v) => (v * 100).toFixed(1) + "%";
const f3 = (v) => v.toFixed(3);

const THEME = {
  name: "TypeProctor",
  headFontFace: "Malgun Gothic",
  bodyFontFace: "Malgun Gothic",
  colors: {
    dk1: "1B2333", lt1: "FFFFFF", dk2: "16304F", lt2: "EEF1F5",
    accent1: "2E6FD8", accent2: "E8892B", accent3: "2E8B57", accent4: "8A94A6", accent5: "C9D6EA", accent6: "B23A48",
    hlink: "2E6FD8", folHlink: "6B4FA0",
  },
};
const HEX = THEME.colors;

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.33 x 7.5
pres.title = "TypeProctor — 타자 리듬으로 대리시험을 잡아내는 AI";
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
const C = pres.SchemeColor;

pres.defineSlideMaster({
  title: "DARK",
  background: { color: HEX.dk2 },
  objects: [],
  slideNumber: { x: 12.4, y: 7.0, w: 0.6, h: 0.3, fontSize: 10, color: "C9D6EA" },
});
pres.defineSlideMaster({
  title: "CONTENT",
  background: { color: HEX.lt1 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.35, w: 12.1, h: 0.85, fontSize: 30, bold: true, color: C.text2, valign: "middle", margin: 0 }, text: "" } },
    { text: { text: "TypeProctor · 인공지능 공학 팀 프로젝트", options: { x: 0.6, y: 7.0, w: 6, h: 0.3, fontSize: 10, color: C.accent4, margin: 0 } } },
  ],
  slideNumber: { x: 12.4, y: 7.0, w: 0.6, h: 0.3, fontSize: 10, color: C.accent4 },
});

// ---------- 공통 요소: 키캡 (이 발표의 시각 모티프)
function keycap(s, x, y, label, opt = {}) {
  const w = opt.w || 0.62, h = opt.h || 0.62;
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.12, fill: { color: opt.fill || C.background2 },
    line: { color: opt.line || C.accent5, width: 1 }, shadow: { type: "outer", color: "1B2333", opacity: 0.18, blur: 2, offset: 1.5, angle: 90 }, objectName: "keycap " + label });
  s.addText(label, { x, y, w, h, align: "center", valign: "middle", fontSize: opt.fontSize || 18, bold: true, color: opt.color || C.text2, margin: 0, isTextBox: true });
}
function card(s, x, y, w, h, opt = {}) {
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.1, fill: { color: opt.fill || C.background2 }, line: { color: opt.line || C.background2, width: 1 }, objectName: opt.name || "card" });
}
function body(s, items, x, y, w, h, opt = {}) {
  const runs = items.map((t, i) => {
    const o = { bullet: opt.bullet !== false, breakLine: i < items.length - 1, paraSpaceAfter: 8 };
    if (typeof t === "string") return { text: t, options: o };
    return { text: t.text, options: { ...o, ...t.options } };
  });
  s.addText(runs, { x, y, w, h, fontSize: opt.fontSize || 16, color: C.text1, valign: "top", margin: 0, isTextBox: true });
}
function stat(s, x, y, w, value, label, color) {
  s.addText(value, { x, y, w, h: 0.9, fontSize: 40, bold: true, color: color || C.accent1, margin: 0, isTextBox: true });
  s.addText(label, { x, y: y + 0.9, w, h: 0.5, fontSize: 13, color: C.text1, margin: 0, isTextBox: true });
}
const chartText = { catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt", dataLabelFontFace: "+mn-lt", legendFontFace: "+mn-lt", titleFontFace: "+mn-lt",
  catAxisLabelColor: "1B2333", valAxisLabelColor: "8A94A6", catAxisLabelFontSize: 12, valAxisLabelFontSize: 11, dataLabelFontSize: 11, legendFontSize: 12,
  valGridLine: { color: "E3E7ED", size: 0.75 }, catGridLine: { style: "none" } };

let n = 0;
const sec = (title) => pres.addSection({ title });
function content(section, title) {
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: section });
  s.addText(title, { placeholder: "title" });
  return s;
}

// =============================================== 1. 표지
sec("도입");
{
  const s = pres.addSlide({ masterName: "DARK", sectionTitle: "도입" });
  const code = [".", "t", "i", "e", "5", "R", "o", "a", "n", "l"];
  code.forEach((k, i) => keycap(s, 0.8 + i * 0.78, 1.0, k, { fill: "22406A", line: "3A5A86", color: "FFFFFF" }));
  keycap(s, 0.8 + 10 * 0.78, 1.0, "Enter", { w: 1.2, fill: HEX.accent2, line: HEX.accent2, color: "FFFFFF", fontSize: 14 });
  s.addText("시험 보는 사람, 정말 본인인가요?", { x: 0.8, y: 2.5, w: 11.8, h: 1.2, fontSize: 44, bold: true, color: "FFFFFF", margin: 0, isTextBox: true });
  s.addText("타자 리듬으로 대리시험을 잡아내는 AI — TypeProctor (타자 감독관)", { x: 0.8, y: 3.75, w: 11.8, h: 0.6, fontSize: 22, color: "C9D6EA", margin: 0, isTextBox: true });
  s.addText("팀원: ○○○ · ○○○ · ○○○ · ○○○", { x: 0.8, y: 5.75, w: 11, h: 0.45, fontSize: 18, bold: true, color: "FFFFFF", margin: 0, isTextBox: true });
  s.addText("인공지능 공학 팀 프로젝트 · 2026", { x: 0.8, y: 6.3, w: 8, h: 0.4, fontSize: 14, color: "C9D6EA", margin: 0, isTextBox: true });
  s.addNotes("인사 후 바로 다음 슬라이드의 퀴즈로 들어갑니다. 팀원 2명이 앞에서 같은 확인 코드를 입력하는 시연을 준비해 두세요.");
}

// =============================================== 2. 같은 코드, 다른 리듬
{
  const s = content("도입", "같은 코드, 다른 리듬 — 어느 쪽이 본인일까요?");
  const x0 = 1.9, scale = 5.6, rowY = { A: 2.0, B: 3.7 };
  for (const who of ["A", "B"]) {
    s.addText(who === "A" ? "사람 A" : "사람 B", { x: 0.6, y: rowY[who], w: 1.2, h: 0.6, fontSize: 18, bold: true, color: C.text2, valign: "middle", margin: 0, isTextBox: true });
    RH[who].forEach((k) => {
      const x = x0 + k.down * scale, w = Math.max(k.hold * scale, 0.12);
      s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: rowY[who] + 0.08, w, h: 0.44, rectRadius: 0.06, fill: { color: who === "A" ? C.accent1 : C.accent2 }, line: { color: who === "A" ? C.accent1 : C.accent2, width: 0.5 }, objectName: `hold ${who} ${k.key}` });
    });
  }
  s.addShape(pres.shapes.LINE, { x: x0, y: 4.65, w: 10.5, h: 0, line: { color: C.accent4, width: 1 } });
  [0, 0.5, 1.0, 1.5, 1.8].forEach((t) => s.addText(t.toFixed(1) + "초", { x: x0 + t * scale - 0.3, y: 4.72, w: 0.6, h: 0.3, fontSize: 11, color: C.accent4, align: "center", margin: 0, isTextBox: true }));
  s.addText("막대 하나 = 키 하나. 막대의 길이 = 키를 누르고 있던 시간, 막대 사이 = 다음 키까지의 간격", { x: 0.6, y: 5.3, w: 12, h: 0.4, fontSize: 14, color: C.accent4, margin: 0, isTextBox: true });
  s.addText("두 사람 모두 「.tie5Roanl」을 입력했습니다. 비밀번호가 같아도 리듬은 사람마다 다릅니다.", { x: 0.6, y: 5.9, w: 12, h: 0.6, fontSize: 18, bold: true, color: C.text1, margin: 0, isTextBox: true });
  s.addNotes(`실제 CMU 데이터의 두 사람(${RH.A_id}, ${RH.B_id})의 세션 8 중앙값입니다. 청중에게 어느 쪽이 등록된 본인인지 맞혀 보게 하고, 정답은 데모에서 공개합니다.`);
}

// =============================================== 3. 문제
sec("비즈니스 정의");
{
  const s = content("비즈니스 정의", "온라인 시험에서는 ID만 넘기면 누구나 본인이 된다");
  const cards = [
    ["대리시험", "무단 자료 참고와 함께 온라인 시험의 대표적 부정행위 유형으로 꼽힌다", "대학 교수법 자료 (2024)"],
    ["카메라 감독의 부담", "시험 중 화면·손·얼굴을 촬영해 제출하게 한 강의도 있다. 학생은 사생활을, 교수는 시간을 쓴다", "연세대 온라인 강의 사례 (2025)"],
    ["대형 강의의 한계", "수강생이 많으면 부정행위자를 일일이 잡아내기 어렵다", "언론 보도 (2025.12)"],
  ];
  cards.forEach(([h, t, src], i) => {
    const x = 0.6 + i * 4.1;
    card(s, x, 1.55, 3.8, 4.4, { name: "problem card" });
    keycap(s, x + 0.35, 1.85, String(i + 1), { fill: "FFFFFF" });
    s.addText(h, { x: x + 0.35, y: 2.7, w: 3.1, h: 0.5, fontSize: 20, bold: true, color: C.text2, margin: 0, isTextBox: true });
    s.addText(t, { x: x + 0.35, y: 3.3, w: 3.1, h: 1.9, fontSize: 15, color: C.text1, valign: "top", margin: 0, isTextBox: true });
    s.addText(src, { x: x + 0.35, y: 5.4, w: 3.1, h: 0.35, fontSize: 11, color: C.accent4, margin: 0, isTextBox: true });
  });
  s.addText("곤란한 사람: 온라인 시험을 운영하는 대학·교수, 그리고 성실하게 응시하는 학생", { x: 0.6, y: 6.2, w: 12, h: 0.45, fontSize: 16, bold: true, color: C.text1, margin: 0, isTextBox: true });
  s.addNotes("출처: 서울대 교수학습개발원 게재 자료(비대면 지필시험 부정행위 방지), 헤럴드경제/다음(연세대 사례), 다음 뉴스 2025.12.12. 수치보다 상황을 떠올리게 하는 것이 목적입니다.");
}

// =============================================== 4. 아이디어
{
  const s = content("비즈니스 정의", "아이디어: 확인 코드를 치는 「리듬」으로 본인인지 확인한다");
  const steps = [
    ["학기 초 등록", "확인 코드를 10회 입력해 내 리듬을 등록"],
    ["시험 시작 시 확인", "같은 코드를 1회 입력 → 등록된 리듬과의 거리 계산"],
    ["교수에게 알림", "거리가 크면 「확인 필요」. 부정행위로 단정하지 않는다"],
  ];
  steps.forEach(([h, t], i) => {
    const x = 0.6 + i * 4.2;
    card(s, x, 1.6, 3.6, 2.2, { fill: i === 2 ? "FDF0E3" : HEX.lt2, name: "step" });
    s.addText(h, { x: x + 0.3, y: 1.8, w: 3.0, h: 0.5, fontSize: 20, bold: true, color: i === 2 ? C.accent2 : C.text2, margin: 0, isTextBox: true });
    s.addText(t, { x: x + 0.3, y: 2.4, w: 3.0, h: 1.2, fontSize: 15, color: C.text1, valign: "top", margin: 0, isTextBox: true });
    if (i < 2) s.addShape(pres.shapes.LINE, { x: x + 3.65, y: 2.7, w: 0.5, h: 0, line: { color: C.accent4, width: 2, endArrowType: "triangle" }, objectName: "arrow" });
  });
  s.addText("좋아지는 점", { x: 0.6, y: 4.2, w: 6, h: 0.45, fontSize: 18, bold: true, color: C.text2, margin: 0, isTextBox: true });
  body(s, ["학생: 방을 비추지 않고, 평소처럼 입력만 하면 된다", "교수: 전원의 녹화가 아니라 「확인 필요」 몇 명만 보면 된다", "대학: 카메라·추가 장비 없이 성적의 신뢰성을 지킨다"], 0.6, 4.75, 6.4, 1.9, { fontSize: 15 });
  card(s, 7.4, 4.2, 5.3, 2.4, { name: "limit card" });
  s.addText("막을 수 있는 것 / 없는 것", { x: 7.7, y: 4.35, w: 4.8, h: 0.45, fontSize: 18, bold: true, color: C.text2, margin: 0, isTextBox: true });
  body(s, [{ text: "O  다른 사람이 대신 입력하는 대리시험", options: { bullet: false } }, { text: "X  본인이 응시하며 AI·타인에게 답을 묻는 경우", options: { bullet: false } }, { text: "→ 카메라 감독·문제 설계와 함께 쓰는 「한 계층」", options: { bullet: false, bold: true } }], 7.7, 4.9, 4.8, 1.6, { fontSize: 15 });
  s.addNotes("선행 사례: Coursera 가 2013년 짧은 문장의 타자 리듬으로 수강생을 확인하는 Signature Track 을 도입했다가, 이후 제출 때마다 하던 타자 확인은 폐지했습니다. 본인을 자주 거부하면 쓰이지 않는다는 교훈 → 평가 지표에서 본인 거부율을 중시하는 이유.");
}

// =============================================== 5. 데이터셋
sec("데이터셋");
{
  const s = content("데이터셋", "CMU 키스트로크 데이터 — 51명이 같은 코드를 400번");
  stat(s, 0.6, 1.6, 2.8, "51명", "피험자");
  stat(s, 3.4, 1.6, 2.8, "400회", "1인당 입력 (8세션 × 50회)");
  stat(s, 0.6, 3.3, 2.8, "20,400행", "전체 데이터");
  stat(s, 3.4, 3.3, 2.8, "0개", "결측값", C.accent3);
  card(s, 6.8, 1.55, 5.9, 4.9, { name: "columns card" });
  s.addText("컬럼 구성 (34개)", { x: 7.1, y: 1.75, w: 5.3, h: 0.45, fontSize: 18, bold: true, color: C.text2, margin: 0, isTextBox: true });
  body(s, ["subject · sessionIndex · rep (누가, 몇 번째 세션, 몇 번째 입력)", "H × 11: 키를 누르고 있던 시간", "DD × 10: 키를 누른 뒤 다음 키를 누르기까지", "UD × 10: 키를 뗀 뒤 다음 키를 누르기까지 (음수 가능)", "단위는 초. 확인 코드 = .tie5Roanl + Enter"], 7.1, 2.35, 5.3, 3.2, { fontSize: 15 });
  s.addText("Killourhy & Maxion (2009). 공식 MD5 와 일치 확인", { x: 7.1, y: 5.75, w: 5.3, h: 0.4, fontSize: 12, color: C.accent4, margin: 0, isTextBox: true });
  s.addText("이 문자열을 그대로 시험의 「확인 코드」로 사용합니다", { x: 0.6, y: 5.3, w: 5.9, h: 0.9, fontSize: 16, bold: true, color: C.text1, margin: 0, isTextBox: true });
  s.addNotes("데이터는 공식 사이트(cs.cmu.edu/~keystroke)에서 받을 수 있고, MD5 470235f9... 로 원본임을 확인했습니다.");
}

// =============================================== 6. 31개 특징
{
  const s = content("데이터셋", "31개 특징 = 누르는 시간(H)과 다음 키까지의 간격(DD, UD)");
  const y = 2.4, sc = 3.2, x0 = 1.4;
  const keys = [{ k: "t", d: 0, u: 0.45 }, { k: "i", d: 0.8, u: 1.35 }];
  keys.forEach(({ k, d, u }, i) => {
    keycap(s, x0 + d * sc - 0.75, y + i * 1.1 - 0.05, k, { w: 0.6, h: 0.6 });
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: x0 + d * sc, y: y + i * 1.1, w: (u - d) * sc, h: 0.5, rectRadius: 0.06, fill: { color: C.accent1 }, line: { color: C.accent1 }, objectName: "press bar" });
    s.addText(`H.${k}`, { x: x0 + d * sc, y: y + i * 1.1, w: (u - d) * sc, h: 0.5, fontSize: 15, bold: true, color: "FFFFFF", align: "center", valign: "middle", margin: 0, isTextBox: true });
  });
  const yDD = 4.2, yUD = 4.9;
  s.addShape(pres.shapes.LINE, { x: x0, y: yDD, w: 0.8 * sc, h: 0, line: { color: C.accent2, width: 2.5, beginArrowType: "triangle", endArrowType: "triangle" } });
  s.addText("DD.t.i = 누른 시각 → 다음 키를 누른 시각", { x: x0 + 0.8 * sc + 0.2, y: yDD - 0.25, w: 6, h: 0.5, fontSize: 15, color: C.text1, margin: 0, isTextBox: true });
  s.addShape(pres.shapes.LINE, { x: x0 + 0.45 * sc, y: yUD, w: 0.35 * sc, h: 0, line: { color: C.accent3, width: 2.5, beginArrowType: "triangle", endArrowType: "triangle" } });
  s.addText("UD.t.i = 뗀 시각 → 다음 키를 누른 시각", { x: x0 + 0.8 * sc + 0.2, y: yUD - 0.25, w: 6, h: 0.5, fontSize: 15, color: C.text1, margin: 0, isTextBox: true });
  card(s, 8.6, 1.6, 4.1, 3.9, { fill: "FDF0E3", name: "negative UD card" });
  s.addText(pct(R.eda.ud_negative_ratio), { x: 8.9, y: 1.9, w: 3.5, h: 0.9, fontSize: 40, bold: true, color: C.accent2, margin: 0, isTextBox: true });
  s.addText("UD 값 중 음수의 비율", { x: 8.9, y: 2.8, w: 3.5, h: 0.4, fontSize: 14, bold: true, color: C.text1, margin: 0, isTextBox: true });
  s.addText("앞 키를 떼기 전에 다음 키를 누르는 「겹쳐 치기」. 언뜻 이상치 같지만 올바른 데이터이므로 지우지 않고, 로그 변환에서도 제외했다", { x: 8.9, y: 3.3, w: 3.5, h: 2.0, fontSize: 14, color: C.text1, valign: "top", margin: 0, isTextBox: true });
  s.addText("키 11개 × H + 이웃한 키 10쌍 × (DD, UD) = 31개", { x: 0.6, y: 5.9, w: 12, h: 0.5, fontSize: 18, bold: true, color: C.text2, margin: 0, isTextBox: true });
  s.addNotes("브라우저에서는 keydown/keyup 시각만 보내고, 31개 특징 계산은 서버가 학습 때와 같은 Python 함수(common/features.py)로 합니다.");
}

// =============================================== 7. EDA
{
  const s = content("데이터셋", "EDA: 시간은 오른쪽 꼬리가 길고, 사람은 점점 빨라진다");
  s.addImage({ path: img("results/eda_distributions.png"), x: 0.6, y: 1.6, w: 7.6, h: 2.03, altText: "H.t 분포 로그 변환 전후와 UD 분포" });
  s.addImage({ path: img("results/eda_session_trend.png"), x: 8.5, y: 1.5, w: 4.2, h: 2.4, altText: "세션별 입력 시간 중앙값" });
  const med = R.eda.total_time_median_by_session;
  body(s, [
    "누르는 시간은 오른쪽 꼬리가 긴 분포 → H·DD 는 로그 변환 (검증 EER: 로그 O " + f3(R["trial_6-4_val_log"]) + " / X " + f3(R["trial_6-4_val_nolog"]) + ")",
    `세션 1 → 8 로 입력 시간 중앙값 ${med["1"]}초 → ${med["8"]}초. 「익숙해짐」이 있다`,
    "그래서 등록(세션 1)과 확인(세션 5–8)을 일부러 떨어뜨려 평가 — 실제 학기 초 등록 → 시험 상황과 같다",
    "2초를 넘는 망설임 간격은 " + pct(R.eda.long_pause_ratio_over_2s) + " 로 극히 적어 그대로 사용",
  ], 0.6, 4.35, 12.1, 2.4, { fontSize: 15 });
  s.addNotes("EDA 결과가 평가 설계(세션을 나눠 평가)와 전처리(로그 변환)를 결정했다는 흐름으로 설명합니다.");
}

// =============================================== 8. 평가 설계
sec("구축과 튜닝");
{
  const s = content("구축과 튜닝", "평가 설계: 처음 보는 사람을, 적은 입력으로 등록해도 맞히는가");
  const groups = [["학습", 33, C.accent1], ["검증", 8, C.accent4], ["테스트", 10, C.accent2]];
  let x = 0.6;
  groups.forEach(([name, cnt, col]) => {
    const w = cnt * 0.2;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 1.6, w, h: 0.75, rectRadius: 0.08, fill: { color: col }, line: { color: col }, objectName: "split " + name });
    s.addText(`${name} ${cnt}명`, { x, y: 1.6, w, h: 0.75, fontSize: 16, bold: true, color: "FFFFFF", align: "center", valign: "middle", margin: 0, isTextBox: true });
    x += w + 0.1;
  });
  s.addText("사람 단위로 분할 — 테스트 10명은 학습에 한 번도 쓰지 않는다", { x: 0.6, y: 2.5, w: 11, h: 0.4, fontSize: 14, color: C.accent4, margin: 0, isTextBox: true });
  for (let i = 0; i < 8; i++) {
    const col = i === 0 ? C.accent1 : i >= 4 ? C.accent2 : C.background2;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 0.6 + i * 1.0, y: 3.35, w: 0.9, h: 0.6, rectRadius: 0.06, fill: { color: col }, line: { color: C.accent5, width: 0.75 }, objectName: "session" });
    s.addText(`S${i + 1}`, { x: 0.6 + i * 1.0, y: 3.35, w: 0.9, h: 0.6, fontSize: 14, bold: true, color: i === 0 || i >= 4 ? "FFFFFF" : C.text1, align: "center", valign: "middle", margin: 0, isTextBox: true });
  }
  s.addText("등록: 세션 1의 첫 K회", { x: 0.6, y: 4.05, w: 3.5, h: 0.4, fontSize: 14, color: C.accent1, bold: true, margin: 0, isTextBox: true });
  s.addText("본인 확인: 세션 5–8 (200회)", { x: 4.6, y: 4.05, w: 4, h: 0.4, fontSize: 14, color: C.accent2, bold: true, margin: 0, isTextBox: true });
  card(s, 9.0, 3.1, 3.7, 3.3, { name: "metric card" });
  s.addText("지표: EER", { x: 9.3, y: 3.3, w: 3.1, h: 0.45, fontSize: 18, bold: true, color: C.text2, margin: 0, isTextBox: true });
  s.addText("본인 거부율과 타인 통과율이 같아지는 지점의 오류율. 낮을수록 좋다. 사람별로 구해 평균 (원 논문과 같은 방식)", { x: 9.3, y: 3.85, w: 3.1, h: 2.4, fontSize: 14, color: C.text1, valign: "top", margin: 0, isTextBox: true });
  body(s, ["타인 시도: 같은 그룹의 다른 사람 각 50회", "등록 횟수 K = 1, 5, 10, 20 으로 바꿔 비교", "임계값은 검증 8명으로 정하고 테스트에 그대로 적용"], 0.6, 4.75, 8.0, 1.9, { fontSize: 15 });
  s.addNotes("원 논문은 등록 200회로 평가하지만, 실제 시험에서 학생에게 200회를 치게 할 수는 없습니다. 그래서 등록 10회를 기본으로 삼았습니다.");
}

// =============================================== 9. 베이스라인과 MLP
{
  const s = content("구축과 튜닝", "출발점: 고전 기법 재현과 MLP 분류 — 그리고 첫 번째 벽");
  card(s, 0.6, 1.55, 5.9, 4.9, { name: "baseline card" });
  s.addText("① 고전 베이스라인 (신경망 없음)", { x: 0.9, y: 1.75, w: 5.4, h: 0.45, fontSize: 18, bold: true, color: C.text2, margin: 0, isTextBox: true });
  s.addText("Scaled Manhattan 거리로 이상 탐지", { x: 0.9, y: 2.25, w: 5.4, h: 0.4, fontSize: 14, color: C.accent4, margin: 0, isTextBox: true });
  stat(s, 0.9, 2.8, 2.6, R.sm_paper_protocol_eer.toFixed(4), "원 논문 방식 재현 EER");
  stat(s, 3.6, 2.8, 2.6, "0.096", "논문 보고값", C.accent4);
  s.addText(`→ 평가 코드는 믿을 수 있다. 하지만 우리 조건(등록 10회)에서는 EER ${f3(R.sm_test_K10)} 로 크게 나빠진다`, { x: 0.9, y: 4.6, w: 5.4, h: 1.5, fontSize: 15, color: C.text1, valign: "top", margin: 0, isTextBox: true });
  card(s, 6.8, 1.55, 5.9, 4.9, { name: "mlp card" });
  s.addText("② MLP 분류 (5장)", { x: 7.1, y: 1.75, w: 5.4, h: 0.45, fontSize: 18, bold: true, color: C.text2, margin: 0, isTextBox: true });
  s.addText("학습 33명을 맞히는 분류기 (128-64, 드롭아웃 0.2)", { x: 7.1, y: 2.25, w: 5.4, h: 0.4, fontSize: 14, color: C.accent4, margin: 0, isTextBox: true });
  stat(s, 7.1, 2.8, 5.0, pct(R.mlp_train_subject_acc_session8), "세션 8 식별 정확도");
  s.addText("문제: 새 학생이 오면 출력층부터 다시 학습해야 한다. 학기마다 수강생이 바뀌는 시험에는 쓸 수 없다", { x: 7.1, y: 4.6, w: 5.4, h: 1.0, fontSize: 15, bold: true, color: C.accent6, valign: "top", margin: 0, isTextBox: true });
  s.addText("→ 등록만으로 쓸 수 있는 Siamese 네트워크로 방향 전환 (4장 3.2.3)", { x: 7.1, y: 5.6, w: 5.4, h: 0.7, fontSize: 15, color: C.text1, valign: "top", margin: 0, isTextBox: true });
  s.addNotes("방향을 바꾼 이유를 비즈니스 조건(수강생이 매 학기 바뀜)과 연결해 설명하는 것이 핵심입니다.");
}

// =============================================== 10. 시행착오 1
{
  const s = content("구축과 튜닝", "시행착오 ①: 트리플렛 학습이 붕괴하고, 오래 하면 외워 버린다");
  s.addImage({ path: img("results/trial_collapse_overfit.png"), x: 0.6, y: 1.5, w: 7.2, h: 3.91, altText: "batch-hard 트리플렛 100 epoch 학습 곡선" });
  body(s, [
    `그리드 서치(차원 × margin × 드롭아웃 12가지) 최고 EER ${f3(R["trial_6-1_best_batch_hard_grid"])} — 고전 기법 ${f3(R.trial_ref_scaled_manhattan_val)} 보다 나쁨`,
    "여러 설정이 소수점 넷째 자리까지 같은 값 → 학습 곡선을 확인",
    "손실이 margin 근처에서 약 20 epoch 정체 = 모든 입력이 한 점에 모이는 「붕괴」",
    `100 epoch 까지 학습하면 손실은 크게 내려가지만 검증 EER ${f3(R["trial_6-2_batch_hard_100ep_val"])} — 학습용 33명을 외운 「과적합」`,
  ], 8.1, 1.6, 4.6, 4.5, { fontSize: 15 });
  s.addText("모두 검증 8명, 등록 K=10 기준", { x: 0.6, y: 5.6, w: 7, h: 0.4, fontSize: 12, color: C.accent4, margin: 0, isTextBox: true });
  s.addNotes("「같은 값이 반복되는 것이 이상하다」는 관찰에서 원인을 찾아간 과정을 그대로 이야기하세요. 이 슬라이드가 바이브 코딩과의 차별점입니다.");
}

// =============================================== 11. 시행착오 2 (해결)
{
  const s = content("구축과 튜닝", "해결: 분류로 먼저 배우고, 트리플렛으로 다듬는다");
  s.addChart(pres.charts.BAR, [{ name: "검증 EER", labels: ["고전 기법", "MLP 은닉층", "트리플렛 (처음부터)", "사전학습 + batch-all"],
    values: [R.trial_ref_scaled_manhattan_val, R.trial_ref_mlp_hidden_val, R["trial_6-1_best_batch_hard_grid"], R["trial_6-3_best_pretrain_batch_all"]] }],
    { x: 0.6, y: 1.5, w: 6.8, h: 4.6, barDir: "bar", chartColors: [HEX.accent4, HEX.accent4, HEX.accent4, HEX.accent1], showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.000",
      showLegend: false, showTitle: true, title: "검증 8명, 등록 K=10 의 EER (낮을수록 좋음)", titleFontSize: 14, titleColor: "1B2333", valAxisMinVal: 0, valAxisMaxVal: 0.35, valAxisLabelFormatCode: "0.00", ...chartText });
  card(s, 7.8, 1.55, 4.9, 4.6, { name: "fix card" });
  s.addText("바꾼 것 두 가지", { x: 8.1, y: 1.75, w: 4.3, h: 0.45, fontSize: 18, bold: true, color: C.text2, margin: 0, isTextBox: true });
  body(s, [
    "붕괴 대책: MLP 분류기(5장)로 먼저 학습해 「사람을 구별하는 은닉층」에서 출발",
    "과적합 대책: 배치 안의 모든 유효 조합을 쓰는 batch-all 손실 + 20 epoch 의 짧은 학습 + 작은 학습률(0.0003)",
    `로그 변환도 다시 확인: O ${f3(R["trial_6-4_val_log"])} / X ${f3(R["trial_6-4_val_nolog"])}`,
  ], 8.1, 2.35, 4.3, 3.6, { fontSize: 15 });
  s.addNotes("margin 0.2/0.5 × 20/40 epoch 를 비교해 margin 0.5, 20 epoch 를 골랐습니다 (results/sweep_pretrain_batch_all.csv). 같은 설정이라도 실행마다 값이 흔들린 적이 있어, 다음 슬라이드에서 더 엄밀하게 확인합니다.");
}

// =============================================== 12. 시행착오 3 (교차검증)
sec("성능 평가");
{
  const s = content("성능 평가", "시행착오 ②: 검증 1위가 테스트에서 꼴찌 → 교차검증으로 다시 비교");
  card(s, 0.6, 1.55, 4.0, 4.6, { fill: "FDF0E3", name: "reversal card" });
  s.addText("테스트 10명, K=10", { x: 0.9, y: 1.75, w: 3.4, h: 0.45, fontSize: 17, bold: true, color: C.text2, margin: 0, isTextBox: true });
  s.addTable([
    [{ text: "방법", options: { bold: true } }, { text: "EER", options: { bold: true } }],
    ["고전 기법", f3(R.sm_test_K10)], ["MLP 은닉층", f3(R.mlp_hidden_test_K10)], ["Siamese", f3(R.siamese_test_K10) + " ± " + f3(R.siamese_test_K10_std)],
  ], { x: 0.9, y: 2.3, w: 3.4, colW: [1.75, 1.65], fontSize: 13, color: "1B2333", border: { type: "solid", color: "E3C9A8", pt: 0.75 }, rowH: 0.42, fontFace: "Malgun Gothic" });
  s.addText("8명·10명은 너무 적어서, 누가 뽑혔는지에 따라 순위가 바뀐다고 판단 → 51명을 5그룹으로 나눈 사람 단위 교차검증(4장)", { x: 0.9, y: 4.25, w: 3.4, h: 1.8, fontSize: 14, color: C.text1, valign: "top", margin: 0, isTextBox: true });
  const K = [5, 10, 20], key = (m, k) => R[`cv5|${m}|${k}|mean`];
  s.addChart(pres.charts.BAR, [
    { name: "고전 기법", labels: K.map((k) => `등록 ${k}회`), values: K.map((k) => key("Scaled Manhattan", k)) },
    { name: "MLP 은닉층", labels: K.map((k) => `등록 ${k}회`), values: K.map((k) => key("MLP 은닉층", k)) },
    { name: "Siamese MLP", labels: K.map((k) => `등록 ${k}회`), values: K.map((k) => key("Siamese MLP", k)) },
  ], { x: 4.9, y: 1.5, w: 7.8, h: 4.7, barDir: "col", barGrouping: "clustered", chartColors: [HEX.accent4, HEX.accent5, HEX.accent1], showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.00",
    showLegend: true, legendPos: "b", showTitle: true, title: "5-fold 교차검증 EER 평균 (51명, 낮을수록 좋음)", titleFontSize: 14, titleColor: "1B2333", valAxisMinVal: 0, valAxisMaxVal: 0.3, valAxisLabelFormatCode: "0.00", ...chartText });
  s.addText(`등록 10회: Siamese ${f3(key("Siamese MLP", 10))} < MLP ${f3(key("MLP 은닉층", 10))} < 고전 ${f3(key("Scaled Manhattan", 10))}. fold 간 편차 ±0.03~0.05 이므로 「경향」으로 해석`, { x: 4.9, y: 6.25, w: 7.8, h: 0.5, fontSize: 13, color: C.text1, margin: 0, isTextBox: true });
  s.addNotes("등록 20회에서는 MLP 은닉층(0.143)과 Siamese(0.149)가 비슷합니다. 결론: 등록 횟수가 적을수록 Siamese 의 장점이 크고, 신경망 2종 모두 고전 기법보다 좋다.");
}

// =============================================== 13. 임계값
{
  const s = content("성능 평가", "임계값: 본인을 덜 거부할수록, 타인도 더 통과한다");
  s.addImage({ path: img("results/far_frr_threshold.png"), x: 0.6, y: 1.5, w: 7.2, h: 4.11, altText: "임계값별 본인 거부율과 타인 통과율" });
  stat(s, 8.2, 1.6, 2.2, pct(R.test_FRR_at_eer), "본인 거부율", C.accent1);
  stat(s, 10.5, 1.6, 2.2, pct(R.test_FAR_at_eer), "타인 통과율", C.accent2);
  s.addText(`기본 임계값 ${f3(R.threshold_eer)} (검증 8명의 EER 지점)을 테스트 10명에 적용한 결과`, { x: 8.2, y: 3.15, w: 4.5, h: 0.7, fontSize: 13, color: C.accent4, margin: 0, isTextBox: true });
  body(s, [
    `본인 거부 5% 를 목표로 하면 임계값 ${f3(R.threshold_frr5)} → 실제 본인 거부 ${pct(R.test_FRR_at_frr5)}, 타인 통과 ${pct(R.test_FAR_at_frr5)}`,
    "KPI(본인 거부 5% 이하)는 현재 모델로는 달성하지 못함",
    "그래서 「확인 필요」에 그치는 설계 + 교수가 슬라이더로 기준을 고르게 했다",
  ], 8.2, 4.0, 4.5, 2.6, { fontSize: 14 });
  s.addNotes("숫자가 좋지 않은 부분도 숨기지 않고 보여 주는 것이 질의응답에서 강합니다. 이 결과를 바탕으로, 다음 섹션에서 팀 자체 브라우저 데이터로 다시 확인합니다.");
}

// =============================================== 14. 시스템 구성
sec("시스템과 데모");
{
  const s = content("시스템과 데모", "시스템 구성: 학습은 Colab, 판정은 노트북 1대의 Flask 서버");
  const box = (x, y, w, h, t, sub, fill, col) => {
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.08, fill: { color: fill }, line: { color: col || C.accent5, width: 1 }, objectName: "arch " + t });
    s.addText([{ text: t, options: { bold: true, fontSize: 16, color: C.text2, breakLine: true } }, { text: sub, options: { fontSize: 12, color: C.text1 } }], { x: x + 0.15, y, w: w - 0.3, h, valign: "middle", margin: 0, isTextBox: true });
  };
  const arrow = (x, y, w, h) => s.addShape(pres.shapes.LINE, { x, y, w, h, line: { color: C.accent4, width: 1.5, endArrowType: "triangle" } });
  box(0.6, 1.6, 3.0, 1.2, "① Colab 학습", "CMU 데이터 → Siamese MLP", HEX.lt2);
  arrow(3.6, 2.2, 0.6, 0);
  box(4.2, 1.6, 3.0, 1.2, "모델 파일", "가중치(npz) · scaler · 임계값", HEX.lt2);
  arrow(5.7, 2.8, 0, 0.8);
  box(4.2, 3.6, 3.0, 1.5, "② Flask 서버", "특징 계산 → 임베딩 → 거리 → 판정 (Docker, NumPy)", "E3EDFB", C.accent1);
  box(0.6, 3.6, 3.0, 1.5, "학생 브라우저", "확인 코드 입력, 키를 누른/뗀 시각 전송", "FFFFFF");
  arrow(3.6, 4.35, 0.6, 0);
  box(8.0, 3.6, 3.2, 1.5, "교수 브라우저", "「확인 필요」 목록, 임계값 슬라이더", "FFFFFF");
  arrow(8.0, 4.35, -0.8, 0);
  box(4.2, 5.6, 3.0, 1.0, "SQLite", "등록 템플릿 · 대조 로그 · 수집 데이터", "FFFFFF");
  arrow(5.7, 5.1, 0, 0.5);
  body(s, ["31개 특징 계산은 학습과 같은 함수(common/features.py)를 서버에서 사용 → 학습·운영 불일치 방지", "앱은 TensorFlow 없이 NumPy 로 추론 (Keras 와 오차 0 확인) → 가벼운 이미지, M1 Mac OK", "모든 판정이 노트북 안에서 끝나 행사장 네트워크에 좌우되지 않음"], 8.0, 1.5, 4.7, 2.0, { fontSize: 13 });
  s.addNotes("API: POST /api/enroll, POST /api/verify, GET /api/results, POST /api/threshold, GET /api/export. 모델 저장·불러오기는 수업 6.4.5 방식(.keras)도 함께 저장합니다.");
}

// =============================================== 15. 데모
{
  const s = content("시스템과 데모", "데모: 본인은 통과, 리듬이 다르면 「확인 필요」");
  s.addImage({ path: img("docs/screens/exam_review.png"), x: 0.6, y: 1.5, w: 6.0, h: 4.15, altText: "시험 시작 화면에서 확인 필요가 표시된 모습" });
  s.addImage({ path: img("docs/screens/teacher.png"), x: 6.9, y: 1.5, w: 4.0, h: 3.47, altText: "교수 대시보드" });
  body(s, ["1. 팀원 A 가 10회 입력해 등록", "2. A 가 시험 시작 → 확인 OK", "3. 팀원 B 가 같은 코드 입력 → 「확인 필요」", "4. 교수 대시보드에서 로그와 임계값 슬라이더 확인"], 11.1, 1.5, 1.9, 4.5, { fontSize: 12, bullet: false });
  s.addText("화면은 자동 입력 프로그램으로 만든 예시입니다. 발표 당일에는 팀원이 직접 입력합니다", { x: 0.6, y: 5.9, w: 12, h: 0.4, fontSize: 12, color: C.accent4, margin: 0, isTextBox: true });
  s.addNotes("앱 임계값은 실험 9에 따라 0.6 입니다. 자체 데이터 기준으로 타인도 약 1/3 은 통과하므로, 팀원 B 는 평소와 확실히 다른 리듬(천천히, 한 손가락 등)으로 입력하면 안정적입니다. 데모가 실패하면 예비 영상으로 전환합니다. 본인이 긴장해서 거부되더라도 「확인 필요가 될 뿐, 시험은 계속된다」는 설계 자체를 설명하면 됩니다.");
}

// =============================================== 16. 실제 데이터 검증 ①
sec("실제 데이터 검증");
{
  const s = content("실제 데이터 검증", "실제 브라우저 데이터로 확인하자 — 타인을 거의 걸러내지 못했다");
  const e7 = BE.exp7;
  s.addChart(pres.charts.BAR, [
    { name: "본인 거부율", labels: ["CMU 테스트 10명", "팀 자체 데이터"], values: [R.test_FRR_at_eer, e7.FRR] },
    { name: "타인 통과율", labels: ["CMU 테스트 10명", "팀 자체 데이터"], values: [R.test_FAR_at_eer, e7.FAR] },
  ], { x: 0.6, y: 1.5, w: 6.4, h: 4.5, barDir: "col", barGrouping: "clustered", chartColors: [HEX.accent1, HEX.accent2], showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0%",
    showLegend: true, legendPos: "b", showTitle: true, title: `같은 모델·같은 임계값 ${f3(e7.threshold)} 에서 비교`, titleFontSize: 14, titleColor: "1B2333", valAxisMinVal: 0, valAxisMaxVal: 1, valAxisLabelFormatCode: "0%", ...chartText });
  card(s, 7.3, 1.55, 5.4, 2.55, { name: "collect card" });
  s.addText("한 일 (실험 7)", { x: 7.6, y: 1.7, w: 4.8, h: 0.45, fontSize: 18, bold: true, color: C.text2, margin: 0, isTextBox: true });
  body(s, [
    "웹 앱 /collect 로 팀원 4명이 직접 입력: 본인 30회 + 다른 3명 각 10회",
    "본인 1~10회째로 등록 → 나머지 20회로 본인 거부율, 3명의 30회로 타인 통과율",
    "앱과 같은 모델·계산으로 평가 (scripts/eval_browser.py)",
  ], 7.6, 2.2, 4.8, 1.8, { fontSize: 13 });
  s.addText("평균 거리 (등록한 리듬과의 거리, 작을수록 「본인 같다」)", { x: 7.3, y: 4.3, w: 5.4, h: 0.4, fontSize: 13, bold: true, color: C.text2, margin: 0, isTextBox: true });
  const md = Object.entries(e7.mean_distance);
  md.forEach(([who, d], i) => {
    const y = 4.72 + i * 0.36, w = d / 1.0 * 3.2;
    s.addText(who, { x: 7.3, y, w: 1.4, h: 0.34, fontSize: 12, color: C.text1, valign: "middle", margin: 0, isTextBox: true });
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 8.75, y: y + 0.04, w, h: 0.26, rectRadius: 0.05, fill: { color: i === 0 ? C.accent1 : C.accent4 }, line: { color: i === 0 ? C.accent1 : C.accent4 }, objectName: "distance bar " + who });
    s.addText(d.toFixed(3), { x: 8.75 + w + 0.08, y, w: 0.8, h: 0.34, fontSize: 12, bold: i === 0, color: C.text1, valign: "middle", margin: 0, isTextBox: true });
  });
  s.addText(`타인 30회 중 ${Math.round(e7.FAR * 30)}회가 OK. 본인과 타인의 거리가 거의 겹쳐서, 임계값을 어디에 두어도 EER ${pct(e7.EER)}`, { x: 0.6, y: 6.3, w: 12.1, h: 0.5, fontSize: 16, bold: true, color: C.accent6, margin: 0, isTextBox: true });
  s.addNotes(`CMU 에서 정한 임계값 1.277 을 그대로 쓰면 본인은 전원 통과하지만, 타인도 거의 전원 통과했습니다 (member1 ${e7.pass.member1}, member2 ${e7.pass.member2}, member3 ${e7.pass.member3}). 본인 거부율을 5% 이하로 맞추는 임계값 ${e7.thr_frr5} 에서도 타인 통과율은 ${pct(e7.FAR_at_thr_frr5)}. 숫자가 나쁜 결과를 그대로 보여 주는 것이 이 발표의 핵심 장면입니다.`);
}

// =============================================== 17. 실제 데이터 검증 ②
{
  const s = content("실제 데이터 검증", "원인 찾기: 방법과 등록을 바꿔도 EER 은 약 40% 그대로");
  const rows = BE.exp8;
  const head = ["판정 방법", "등록에 쓴 회", "EER", "본인 전원 통과 시 타인 통과율"].map((t) => ({ text: t, options: { bold: true, fill: { color: HEX.lt2 } } }));
  s.addTable([head, ...rows.map((r) => [r.method, r.enroll, pct(r.EER), pct(r.FAR_all_pass)])],
    { x: 0.6, y: 1.55, w: 7.0, colW: [2.1, 1.5, 1.1, 2.3], fontSize: 13, color: "1B2333", border: { type: "solid", color: "D5DBE5", pt: 0.75 }, rowH: 0.45, fontFace: "Malgun Gothic" });
  s.addText("실험 8 · 본인 테스트는 21~30회째(10회)로 고정, 타인 30회. 본인 테스트가 10회뿐이라 1회 = 10%p", { x: 0.6, y: 4.85, w: 7.0, h: 0.6, fontSize: 12, color: C.accent4, margin: 0, isTextBox: true });
  card(s, 7.9, 1.55, 4.8, 4.6, { name: "cause card" });
  s.addText("판단", { x: 8.2, y: 1.75, w: 4.2, h: 0.45, fontSize: 18, bold: true, color: C.text2, margin: 0, isTextBox: true });
  body(s, [
    "고전 기법으로 바꿔도, 익숙해진 뒤 등록해도, 등록을 20회로 늘려도 개선되지 않음",
    "→ 모델·설정이 아니라 「데이터」의 문제 (도메인 시프트)",
    "CMU: 같은 코드를 400회, 연구실의 같은 장비 / 우리: 30회 이하, 브라우저·Mac 키보드",
    "리듬이 아직 안정되지 않았고, 짧은 코드 1개로는 4명의 차이가 잘 드러나지 않음",
  ], 8.2, 2.3, 4.2, 3.8, { fontSize: 14 });
  s.addText(`결정: 앱 임계값을 1.277 → ${BE.app_threshold} 로 변경 (자체 데이터의 EER 지점 부근). 본인도 가끔 「확인 필요」가 되지만, 교수 확인 요청이므로 허용`, { x: 0.6, y: 5.6, w: 7.0, h: 0.9, fontSize: 14, bold: true, color: C.text1, valign: "top", margin: 0, isTextBox: true });
  s.addNotes("CMU 교차검증에서 보였던 신경망의 우위(Siamese 0.175 vs 고전 0.230)도 우리 데이터에서는 사라졌습니다. 더 개선하려면 대규모 데이터 수집이 필요해, 이번 기간에는 실험을 여기서 멈추고 향후 과제로 정리했습니다 (EXPERIMENT_LOG 7~9).");
}

// =============================================== 18. 한계와 향후 과제
sec("정리");
{
  const s = content("정리", "한계와 향후 과제");
  const cols = [
    ["막을 수 없는 것", ["본인이 응시하며 AI나 타인에게 답을 묻는 경우", "→ 카메라 감독·문제 설계와 조합하는 「한 계층」", "그래서 자동 판정이 아니라 「확인 필요」 알림으로 설계"]],
    ["확인된 한계", ["연구실 데이터로 만든 모델은 실제 브라우저 입력으로 옮겨지지 않았다 (타인 통과 96.7%)", "적은 입력 횟수로는 리듬이 안정되지 않는다", "자체 데이터는 4명뿐 → 수치의 불확실성이 크다"]],
    ["향후 과제", ["실제 환경에서 데이터 수집: 여러 날에 걸쳐 1인 수백 회", "자체 데이터로 미세조정 (도메인 적응)", "더 긴 코드·여러 문장으로 판정", "답안 작성 중에도 확인하는 연속 인증"]],
  ];
  cols.forEach(([h, items], i) => {
    const x = 0.6 + i * 4.1;
    card(s, x, 1.55, 3.8, 4.9, { name: "next card" });
    s.addText(h, { x: x + 0.3, y: 1.8, w: 3.2, h: 0.5, fontSize: 19, bold: true, color: i === 1 ? C.accent6 : C.text2, margin: 0, isTextBox: true });
    body(s, items, x + 0.3, 2.5, 3.2, 3.8, { fontSize: 14 });
  });
  s.addText("개인정보: 타자 리듬은 행동 생체 정보 → 동의를 받고 수집, 발표 후 삭제", { x: 0.6, y: 6.6, w: 12, h: 0.35, fontSize: 13, color: C.accent4, margin: 0, isTextBox: true });
  s.addNotes("향후 과제는 실험 결과에서 나온 것이라는 점을 강조합니다. 예: 「익숙해진 뒤 등록」이 효과가 없었던 것은 30회로는 아직 익숙해지지 않았기 때문일 수 있다 → 여러 날 수백 회 수집.");
}

// =============================================== 19. 마무리
{
  const s = pres.addSlide({ masterName: "DARK", sectionTitle: "정리" });
  s.addText("정리", { x: 0.8, y: 0.7, w: 11, h: 0.8, fontSize: 36, bold: true, color: "FFFFFF", margin: 0, isTextBox: true });
  const pts = [
    ["문제", "온라인 시험의 대리시험을, 카메라 없이 「타자 리듬」으로 걸러낸다"],
    ["모델", "MLP 사전학습 + 트리플렛 Siamese. 처음 보는 사람도 10회 등록으로 판정"],
    ["CMU 결과", `교차검증 EER: Siamese ${f3(R["cv5|Siamese MLP|10|mean"])} vs 고전 ${f3(R["cv5|Scaled Manhattan|10|mean"])} (등록 10회)`],
    ["실제 데이터", `팀 자체 입력에서는 타인 통과 ${pct(BE.exp7.FAR)} — 데이터 차이가 가장 큰 벽`],
    ["배운 점", "붕괴·과적합·작은 검증 집합·도메인 시프트 — 숫자를 의심하고 다시 확인하는 과정"],
  ];
  pts.forEach(([k, t], i) => {
    keycap(s, 0.8, 1.55 + i * 0.9, k, { w: 1.7, h: 0.7, fill: "22406A", line: "3A5A86", color: "FFFFFF", fontSize: 15 });
    s.addText(t, { x: 2.8, y: 1.55 + i * 0.9, w: 9.8, h: 0.7, fontSize: 18, color: "FFFFFF", valign: "middle", margin: 0, isTextBox: true });
  });
  s.addText("질문 받겠습니다", { x: 0.8, y: 6.2, w: 8, h: 0.6, fontSize: 24, bold: true, color: HEX.accent2, margin: 0, isTextBox: true });
  s.addNotes("예상 질문: 패스키 시대에 필요한가 / 본인이 ChatGPT 를 쓰면 / 컨디션·키보드가 바뀌면 / 선행 연구보다 낮은 이유 — docs/HANDOFF.md 의 예상 질문 참고.");
}

(async () => {
  const out = path.join(__dirname, "TypeProctor_발표자료.pptx");
  await pres.writeFile({ fileName: out });
  await applyTheme(out, THEME);
  console.log("written", out);
})();
