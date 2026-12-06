"""Antarmuka StockWise untuk analisis persediaan dan tanya jawab."""
import base64
import os
from pathlib import Path

import streamlit as st

from assistant import SUGGESTIONS, num
from engine import EXAMPLE_DATA, THRESHOLDS, WHY, analyze, display_status, stock_scenario
from general_ai import GENERAL_SUGGESTIONS, MODES, respond

ROOT = Path(__file__).resolve().parent
PAGES = ("Beranda", "Analisis Persediaan", "Tanya StockWise")
STATUS = {
    "KRITIS": ("Stok kritis", "danger"),
    "MENDESAK": ("Pengadaan mendesak", "warning"),
    "PERLU PENGADAAN": ("Perlu pengadaan", "warning"),
    "TERKENDALI": ("Stok terkendali", "good"),
}

st.set_page_config(
    page_title="StockWise | Persediaan Bahan Baku",
    layout="wide",
    initial_sidebar_state="collapsed",
)
def asset_path(name):
    for directory in (ROOT / "assets", ROOT):
        path = directory / name
        if path.is_file():
            return path
    return None


stylesheet = asset_path("stockwise.css")
if stylesheet:
    st.html(f"<style>{stylesheet.read_text(encoding='utf-8')}</style>")


def navigate(page):
    st.session_state["page"] = page


def status_label(result):
    label, tone = STATUS[result["status"]]
    return f'<span class="stock-status {tone}">{label}</span>'


def metric_strip(data, coverage):
    metrics = (
        ("Stok saat ini", data["current_stock"], "ton"),
        ("Batas pesan ulang", data["reorder_point"], "ton"),
        ("Cakupan stok", coverage, "hari"),
        ("Waktu tunggu", data["lead_time_days"], "hari"),
    )
    cards = (
        f'<div class="metric"><dt>{label}</dt><dd>{num(value)} <small>{unit}</small></dd></div>'
        for label, value, unit in metrics
    )
    st.html('<dl class="metric-strip">' + "".join(cards) + "</dl>")


def show_status(result):
    coverage = result["metrics"]["coverage_days"]
    gap = result["metrics"]["gap_days"]
    data = result["input"]
    if result["status"] == "KRITIS":
        summary = (
            f"Stok cukup untuk sekitar {num(coverage)} hari. Dengan waktu tunggu "
            f"{num(data['lead_time_days'])} hari, ada potensi kekurangan selama sekitar "
            f"{num(gap)} hari jika pemakaian tetap."
        )
    elif result["status"] == "MENDESAK":
        summary = "Stok sudah di bawah batas pesan ulang dan waktu tunggu pemasok cukup panjang."
    elif result["status"] == "PERLU PENGADAAN":
        summary = "Stok sudah di bawah batas pesan ulang. Tinjau kebutuhan pemesanan kembali."
    else:
        summary = "Stok mencapai batas pesan ulang dan cakupannya cukup untuk waktu tunggu yang diisi."
    st.html(f'<div class="result-note">{status_label(result)}<p>{summary}</p></div>')


def show_comparison(title, values, unit):
    limit = max(1, *(value for _, value in values))
    rows = []
    for label, value in values:
        rows.append(
            f'<div class="chart-row"><div><span>{label}</span>'
            f'<strong>{num(value)} {unit}</strong></div>'
            f'<div class="track"><div style="width:{100 * value / limit:.4f}%"></div></div></div>'
        )
    st.html(f'<div class="comparison"><h3>{title}</h3>{"".join(rows)}</div>')


@st.cache_data
def warehouse_photo(path):
    return base64.b64encode(path.read_bytes()).decode("ascii")


def home():
    photo = asset_path("gudang.jpg")
    image = ""
    if photo and stylesheet:
        image = (
            f'<img src="data:image/jpeg;base64,{warehouse_photo(photo)}" '
            'alt="Lorong gudang dengan rak penyimpanan palet">'
        )
    st.html(f'''
    <section class="hero">
      <div class="hero-copy">
        <div class="material"><span>PP</span> Polypropylene</div>
        <h1>Cek stok<br>bahan baku</h1>
        <p>Lihat berapa lama stok bisa bertahan, kapan perlu pesan ulang, dan apa yang perlu dicek sebelum pasokan berikutnya datang.</p>
      </div>
      {image}
    </section>
    ''')
    with st.container(key="home_actions"):
        left, right = st.columns([1, 1], gap="small")
        with left:
            st.button(
                "Mulai analisis", type="primary", on_click=navigate, args=(PAGES[1],),
                icon=":material/arrow_forward:", use_container_width=True,
            )
        with right:
            st.button(
                "Tanya StockWise", on_click=navigate, args=(PAGES[2],),
                icon=":material/forum:", use_container_width=True,
            )

    result = st.session_state.get("result")
    st.subheader("Ringkasan stok")
    if result:
        st.caption("Dari analisis terakhir di sesi ini.")
        data = result["input"]
        show_status(result)
    else:
        st.caption("Contoh data Polypropylene (PP). Masukkan angka persediaanmu untuk melihat hasil sendiri.")
        data = EXAMPLE_DATA
    metric_strip(data, data["current_stock"] / data["daily_demand"])


def analysis_form():
    data = st.session_state.get("last_input", EXAMPLE_DATA)
    with st.form("inventory"):
        left, right = st.columns(2, gap="large")
        with left:
            st.markdown("#### Stok dan pemakaian")
            stock = st.number_input(
                "Stok saat ini (ton)", min_value=0., value=float(data["current_stock"]),
                step=5., help=WHY["current_stock"],
            )
            daily = st.number_input(
                "Kebutuhan harian (ton/hari)", min_value=.1, value=float(data["daily_demand"]),
                step=.5, help=WHY["daily_demand"],
            )
            rop = st.number_input(
                "Batas pesan ulang (ton)", min_value=0., value=float(data["reorder_point"]),
                step=5., help=WHY["reorder_point"],
            )
            trend = st.number_input(
                "Perubahan permintaan (%)", min_value=-100., max_value=500.,
                value=float(data["demand_change_pct"]), step=5., help=WHY["demand_change_pct"],
            )
        with right:
            st.markdown("#### Gudang dan pemasok")
            lead = st.number_input(
                "Waktu tunggu pemasok (hari)", min_value=0, value=int(data["lead_time_days"]),
                step=1, help=WHY["lead_time_days"],
            )
            warehouse = st.number_input(
                "Keterisian gudang (%)", min_value=0, max_value=100,
                value=int(data["warehouse_utilization_pct"]), help=WHY["warehouse_utilization_pct"],
            )
            options = ["Tersedia", "Tidak tersedia"]
            main = st.selectbox(
                "Pemasok utama", options, index=int(not data["main_supplier_available"]),
                help=WHY["main_supplier_available"],
            )
            backup = st.selectbox(
                "Pemasok alternatif", options, index=int(not data["backup_supplier_available"]),
                help=WHY["backup_supplier_available"],
            )
        submitted = st.form_submit_button(
            "Analisis Sekarang", type="primary", icon=":material/arrow_forward:",
        )
    if not submitted:
        return
    values = dict(
        current_stock=stock, daily_demand=daily, reorder_point=rop, demand_change_pct=trend,
        lead_time_days=lead, warehouse_utilization_pct=warehouse,
        main_supplier_available=main == options[0], backup_supplier_available=backup == options[0],
    )
    try:
        result = analyze(values)
    except ValueError as exc:
        st.error(str(exc))
        return
    st.session_state.update(result=result, last_input=values)
    st.session_state["chat_history"] = []


def show_findings(result):
    data = result["input"]
    facts = result["initial_facts"]
    with st.expander("Rincian permintaan, gudang, dan pemasok"):
        st.markdown(
            f"- **Permintaan:** berubah {num(data['demand_change_pct'])}% "
            f"({'melewati' if facts['demand_increasing'] else 'tidak melewati'} ambang kenaikan).\n"
            f"- **Gudang:** terisi {num(data['warehouse_utilization_pct'])}% "
            f"(ambang hampir penuh {THRESHOLDS['warehouse_nearly_full_pct']}%).\n"
            f"- **Pemasok utama:** {'tersedia' if data['main_supplier_available'] else 'tidak tersedia'}.\n"
            f"- **Pemasok alternatif:** {'tersedia' if data['backup_supplier_available'] else 'tidak tersedia'}."
        )
    scenario = stock_scenario(result)
    if scenario:
        with st.expander("Simulasi kecukupan stok"):
            st.write(
                f"Dengan input lain tetap, stok {num(scenario['input']['current_stock'])} ton "
                f"mencukupi {num(scenario['metrics']['coverage_days'])} hari. "
                f"Status simulasi: {display_status(scenario)}."
            )
            st.caption("Simulasi ini belum menghitung jumlah pemesanan optimal.")


def analysis_page():
    st.title("Analisis persediaan")
    st.write("Sesuaikan data Polypropylene (PP) dengan kondisi gudang dan pemasokmu.")
    analysis_form()
    result = st.session_state.get("result")
    if not result:
        return

    st.divider()
    st.subheader("Hasil analisis")
    show_status(result)
    data = result["input"]
    coverage = data["current_stock"] / data["daily_demand"]
    metric_strip(data, coverage)
    left, right = st.columns(2)
    with left:
        show_comparison(
            "Stok dan batas pesan ulang",
            (("Stok saat ini", data["current_stock"]), ("Batas pesan ulang", data["reorder_point"])),
            "ton",
        )
    with right:
        show_comparison(
            "Cakupan dan waktu tunggu",
            (("Cakupan stok", coverage), ("Waktu tunggu", data["lead_time_days"])),
            "hari",
        )
    st.subheader("Yang perlu ditindaklanjuti")
    recommendations = result["recommendations"]
    if recommendations:
        st.markdown("\n".join(f"- **{item['title']}** — {item['detail']}" for item in recommendations))
    else:
        st.write("Belum ada tindak lanjut yang dipicu aturan. Pantau perubahan stok dan pasokan.")
    show_findings(result)
    st.button(
        "Tanya soal hasil ini", on_click=navigate, args=(PAGES[2],),
        icon=":material/forum:",
    )


def api_config():
    key = os.getenv("OPENAI_API_KEY", "")
    model = os.getenv("OPENAI_MODEL", "gpt-4.1-mini")
    try:
        key = st.secrets.get("OPENAI_API_KEY", key)
        model = st.secrets.get("OPENAI_MODEL", model)
    except FileNotFoundError:
        pass
    return str(key).strip(), str(model).strip() or "gpt-4.1-mini"


def show_message(item):
    role = item["role"]
    with st.chat_message(role, avatar=":material/inventory_2:" if role == "assistant" else None):
        if role == "assistant":
            if item.get("source", "stock") == "stock":
                st.caption("Sistem pakar StockWise")
            elif item.get("ok", True):
                st.caption("Jawaban umum · OpenAI")
            else:
                st.caption("Status layanan umum")
        st.markdown(item["content"])


def chat_context(result, api_key):
    with st.container(border=True):
        st.markdown("#### Data stok")
        if result:
            data = result["input"]
            st.html(status_label(result))
            st.write(
                f"**{num(data['current_stock'])} ton** tersedia · "
                f"cakupan **{num(result['metrics']['coverage_days'])} hari**"
            )
        else:
            st.write("Belum ada data analisis di sesi ini.")
        st.button("Buka analisis", on_click=navigate, args=(PAGES[1],), use_container_width=True)
    if not api_key:
        st.caption("Tanya jawab umum belum aktif. Pertanyaan persediaan tetap tersedia.")
    else:
        st.caption("Pertanyaan umum diproses oleh OpenAI. Hasil analisis stok tidak ikut dikirim.")


def assistant_page():
    st.title("Tanya StockWise")
    st.write("Tanyakan hasil analisis stok atau bahas topik lain lewat mode Umum.")
    result = st.session_state.get("result")
    history = st.session_state.setdefault("chat_history", [])
    key, model = api_config()
    left, right = st.columns([2.3, 1], gap="large")

    with right:
        mode = st.selectbox("Topik percakapan", MODES, key="sw_hybrid_mode")
        chat_context(result, key)
        if history and st.button("Hapus percakapan", use_container_width=True):
            history.clear()
            st.rerun()

    with left:
        thread = st.container(height=360, border=True)
        with thread:
            if not history:
                with st.chat_message("assistant", avatar=":material/inventory_2:"):
                    st.write("Halo! Ada yang ingin kamu tanyakan?")
            for item in history:
                show_message(item)

        prompts = {
            "Persediaan": SUGGESTIONS[:2],
            "Umum": GENERAL_SUGGESTIONS[:2],
            "Otomatis": (SUGGESTIONS[0], GENERAL_SUGGESTIONS[1]),
        }[mode]
        chosen = None
        for column, question in zip(st.columns(2), prompts):
            with column:
                if st.button(question, use_container_width=True):
                    chosen = question

        prompt = st.chat_input("Tulis pertanyaan…", max_chars=1500)
        question = (prompt or chosen or "").strip()
        if question:
            question_mode = mode
            if not prompt:
                question_mode = "Umum" if question in GENERAL_SUGGESTIONS else "Persediaan"
            with thread:
                with st.chat_message("user"):
                    st.markdown(question)
                with st.spinner("Menyiapkan jawaban…"):
                    reply = respond(question, result, question_mode, history, key, model)
                show_message({"role": "assistant", **reply})
            history.extend((
                {"role": "user", "content": question, "source": reply["source"], "ok": reply["ok"]},
                {"role": "assistant", **reply},
            ))


def header():
    with st.container(key="stockwise_header"):
        brand, menu = st.columns([1, 2], vertical_alignment="center")
        with brand:
            st.html('''
            <div class="brand">
              <span class="brand-icon" aria-hidden="true"><i></i><i></i><i></i></span>
              <strong>StockWise</strong>
            </div>
            ''')
        with menu:
            page = st.radio("Navigasi", PAGES, horizontal=True, key="page", label_visibility="collapsed")
    return page


VIEWS = dict(zip(PAGES, (home, analysis_page, assistant_page)))
VIEWS[header()]()
