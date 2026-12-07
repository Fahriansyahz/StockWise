"""Antarmuka StockWise untuk analisis persediaan dan tanya jawab."""
import base64
import json
import math
from datetime import datetime
from zoneinfo import ZoneInfo
from pathlib import Path

import altair as alt
import streamlit as st

from assistant import SUGGESTIONS, answer, num
from engine import EXAMPLE_DATA, RULES, THRESHOLDS, WHY, analyze, display_status, stock_scenario

ROOT = Path(__file__).resolve().parent
PAGES = ("Beranda", "Analisis Persediaan", "Riwayat", "Tanya StockWise")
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
                "Tanya StockWise", on_click=navigate, args=(PAGES[3],),
                icon=":material/forum:", use_container_width=True,
            )

    result = st.session_state.get("result")
    st.subheader("Ringkasan stok")
    if result:
        st.caption(f"Analisis terakhir · {material_name(result)}")
        data = result["input"]
        show_status(result)
    else:
        st.caption("Contoh data Polypropylene (PP). Masukkan angka persediaanmu untuk melihat hasil sendiri.")
        data = EXAMPLE_DATA
    metric_strip(data, data["current_stock"] / data["daily_demand"])


def material_name(result):
    return result["input"].get("material", "Polypropylene (PP)")


def analysis_form():
    data = st.session_state.get("last_input", EXAMPLE_DATA)
    with st.form("inventory"):
        material = st.text_input(
            "Nama bahan baku", value=data.get("material", "Polypropylene (PP)"), max_chars=80,
        )
        auto_rop = st.checkbox("Hitung batas pesan ulang otomatis", value=data.get("auto_rop", False))
        safety_stock = st.number_input(
            "Stok pengaman untuk perhitungan otomatis (ton)", min_value=0.,
            value=float(data.get("safety_stock", 0.)), step=1.,
            help="Batas pesan ulang = kebutuhan harian × waktu tunggu + stok pengaman.",
        )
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
                "Batas pesan ulang manual (ton)", min_value=0., value=float(data["reorder_point"]),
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
    if not material.strip():
        st.error("Isi nama bahan baku sebelum menjalankan analisis.")
        return
    values = dict(
        material=material.strip(), auto_rop=auto_rop, safety_stock=safety_stock,
        current_stock=stock, daily_demand=daily,
        reorder_point=daily * lead + safety_stock if auto_rop else rop,
        demand_change_pct=trend,
        lead_time_days=lead, warehouse_utilization_pct=warehouse,
        main_supplier_available=main == options[0], backup_supplier_available=backup == options[0],
    )
    try:
        result = analyze(values)
    except ValueError as exc:
        st.error(str(exc))
        return
    date = datetime.now(ZoneInfo("Asia/Jakarta")).isoformat(timespec="microseconds")
    st.session_state.setdefault("inventory_history", []).append({"date": date, "input": values})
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
    st.write("Isi data bahan baku dalam ton. Pilih batas pesan ulang manual atau otomatis.")
    analysis_form()
    result = st.session_state.get("result")
    if not result:
        return

    st.divider()
    st.subheader(f"Hasil analisis · {material_name(result)}")
    show_status(result)
    data = result["input"]
    coverage = data["current_stock"] / data["daily_demand"]
    metric_strip(data, coverage)
    if data.get("auto_rop"):
        st.caption(
            f"Batas pesan ulang otomatis: {num(data['daily_demand'])} ton/hari × "
            f"{num(data['lead_time_days'])} hari + {num(data['safety_stock'])} ton stok pengaman."
        )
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
    with st.expander("Lihat proyeksi stok", expanded=True):
        show_projection(data)
    show_rules(result)
    st.subheader("Yang perlu ditindaklanjuti")
    recommendations = result["recommendations"]
    if recommendations:
        st.markdown("\n".join(f"- **{item['title']}** — {item['detail']}" for item in recommendations))
    else:
        st.write("Belum ada tindak lanjut yang dipicu aturan. Pantau perubahan stok dan pasokan.")
    show_findings(result)
    st.button(
        "Tanya soal hasil ini", on_click=navigate, args=(PAGES[3],),
        icon=":material/forum:",
    )


def show_projection(data):
    lead = data["lead_time_days"]
    days = max(1, lead)
    daily = data["daily_demand"]
    stock = data["current_stock"]
    points = [{"Hari": 0, "Stok (ton)": stock}]
    depletion = stock / daily
    if 0 < depletion < days:
        points.append({"Hari": round(depletion, 4), "Stok (ton)": 0})
    points.append({"Hari": days, "Stok (ton)": max(0, stock - daily * days)})
    line = alt.Chart(alt.Data(values=points)).mark_area(
        line={"color": "#315b47"}, color="#a8cdb5", opacity=0.55, point=True,
    ).encode(x="Hari:Q", y="Stok (ton):Q", tooltip=["Hari:Q", "Stok (ton):Q"])
    arrival = alt.Chart(alt.Data(values=[{"Hari": lead}])).mark_rule(
        color="#a65a30", strokeDash=[5, 4], size=2,
    ).encode(x="Hari:Q", tooltip=[alt.Tooltip("Hari:Q", title="Waktu tunggu pemasok")])
    st.altair_chart((line + arrival).properties(height=235), use_container_width=True)
    st.caption("Garis putus-putus menunjukkan waktu tunggu pemasok. Proyeksi memakai pemakaian harian tetap tanpa pasokan masuk.")


def show_rules(result):
    with st.expander(f"Penelusuran aturan · {len(result['trace'])}/{len(RULES)} aktif"):
        st.caption(
            f"Ambang prototipe: waktu tunggu panjang > {THRESHOLDS['lead_time_long_days']} hari, "
            f"gudang hampir penuh > {THRESHOLDS['warehouse_nearly_full_pct']}%, "
            f"dan kenaikan permintaan > {THRESHOLDS['demand_increase_pct']}%. "
            "Ambang perlu divalidasi dengan data operasional."
        )
        for step in result["trace"]:
            st.markdown(f"**{step['step']}. {step['rule_id']} · {step['rule_name']}**")
            st.write(step["reason"])
        active = set(result["fired_rules"])
        inactive = [rule["id"] for rule in RULES if rule["id"] not in active]
        if inactive:
            st.caption("Aturan yang tidak terpicu: " + ", ".join(inactive))


def import_history(file):
    entries = json.load(file)
    if not isinstance(entries, list):
        raise ValueError("Berkas riwayat harus berisi daftar analisis.")
    imported = []
    for entry in entries:
        date = datetime.fromisoformat(entry["date"])
        data = entry["input"]
        if not isinstance(data, dict):
            raise ValueError("Data persediaan tidak valid.")
        material = data.get("material", "Polypropylene (PP)")
        if date.tzinfo is None or not isinstance(material, str) or not material.strip():
            raise ValueError("Nama bahan atau waktu analisis tidak valid.")
        for key, default in EXAMPLE_DATA.items():
            if isinstance(default, bool):
                if type(data[key]) is not bool:
                    raise ValueError("Status pemasok tidak valid.")
            elif type(data[key]) not in (float, int) or not math.isfinite(data[key]):
                raise ValueError("Angka persediaan tidak valid.")
        analyze(data)
        imported.append({"date": date.isoformat(), "input": data})
    return imported


def history_page():
    st.title("Riwayat persediaan")
    st.caption("Riwayat tersedia selama sesi ini. Unduh salinan JSON untuk dibuka kembali di sesi berikutnya.")
    history = st.session_state.setdefault("inventory_history", [])
    with st.expander("Impor salinan riwayat"):
        file = st.file_uploader("Pilih berkas riwayat StockWise", type="json")
        if st.button("Impor riwayat", disabled=file is None):
            try:
                imported = import_history(file)
            except (ValueError, KeyError, TypeError, OverflowError):
                st.error("Berkas riwayat tidak valid. Gunakan JSON hasil ekspor StockWise.")
            else:
                by_entry = {json.dumps(item, sort_keys=True): item for item in history + imported}
                history[:] = by_entry.values()
                st.success("Riwayat berhasil dimuat.")
    if not history:
        st.info("Belum ada catatan. Jalankan analisis persediaan untuk membuat catatan pertama.")
        return
    materials = sorted({item["input"].get("material", "Polypropylene (PP)") for item in history})
    material = st.selectbox("Bahan baku", materials)
    rows = []
    ordered = sorted(history, key=lambda item: datetime.fromisoformat(item["date"]))
    for item in ordered:
        result = analyze(item["input"])
        if material_name(result) == material:
            rows.append({
                "Waktu": datetime.fromisoformat(item["date"]).astimezone(ZoneInfo("Asia/Jakarta")).isoformat(),
                "Stok (ton)": result["input"]["current_stock"],
                "Cakupan (hari)": result["metrics"]["coverage_days"],
                "Status": STATUS[result["status"]][0],
            })
    st.subheader(f"{material} · {len(rows)} analisis")
    metric = st.radio("Grafik", ["Stok (ton)", "Cakupan (hari)"], horizontal=True)
    trend = alt.Chart(alt.Data(values=rows)).mark_line(color="#315b47", point=True).encode(
        x=alt.X("Waktu:T", title="Waktu analisis"), y=alt.Y(f"{metric}:Q"),
        tooltip=["Waktu:N", "Stok (ton):Q", "Cakupan (hari):Q", "Status:N"],
    )
    st.altair_chart(trend.properties(height=235), use_container_width=True)
    st.dataframe(list(reversed(rows)), hide_index=True, use_container_width=True)
    st.download_button(
        "Unduh riwayat semua bahan", json.dumps(history, ensure_ascii=False, indent=2),
        "riwayat-stockwise.json", mime="application/json",
    )


def show_message(role, content):
    with st.chat_message(role, avatar=":material/inventory_2:" if role == "assistant" else None):
        st.markdown(content)


def assistant_page():
    st.title("Tanya StockWise")
    st.write("Tanyakan status stok, kecukupan bahan, aturan yang aktif, atau tindak lanjut.")
    result = st.session_state.get("result")
    history = st.session_state.setdefault("chat_history", [])
    left, right = st.columns([2.3, 1], gap="large")

    with right, st.container(border=True):
        if result:
            st.subheader(material_name(result))
            st.html(status_label(result))
            st.write(f"Cakupan **{num(result['metrics']['coverage_days'])} hari**")
        else:
            st.write("Belum ada hasil analisis.")
        st.button("Buka analisis", on_click=navigate, args=(PAGES[1],), use_container_width=True)
        if history and st.button("Hapus percakapan"):
            history.clear()
            st.rerun()

    with left:
        thread = st.container(height=340, border=True)
        with thread:
            if not history:
                show_message("assistant", "Halo! Apa yang ingin kamu cek dari persediaanmu?")
            for item in history:
                if item.get("source", "stock") == "stock":
                    show_message(item["role"], item["content"])
        chosen = None
        for column, question in zip(st.columns(2), SUGGESTIONS[:2]):
            with column:
                if st.button(question, use_container_width=True):
                    chosen = question
        prompt = st.chat_input("Tulis pertanyaan persediaan…", max_chars=1500)
        question = (prompt or chosen or "").strip()
        if question:
            reply = answer(question, result)
            with thread:
                show_message("user", question)
                show_message("assistant", reply)
            history.extend((
                {"role": "user", "content": question},
                {"role": "assistant", "content": reply},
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


VIEWS = dict(zip(PAGES, (home, analysis_page, history_page, assistant_page)))
VIEWS[header()]()
