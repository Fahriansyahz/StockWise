"""Asisten percakapan berbasis aturan dan hasil inferensi StockWise (tanpa API)."""
import re
from engine import WHY, THRESHOLDS, RULES, display_status, stock_scenario

SUGGESTIONS = [
    'Kenapa stok saya masuk status ini?',
    'Apa tindak lanjut yang disarankan?',
    'Stok ini cukup berapa hari?',
    'Supaya aman, stok minimal berapa?'
]

def num(x):
    return f'{x:,.2f}'.rstrip('0').rstrip('.').replace(',', 'X').replace('.', ',').replace('X', '.')

def normalize(q):
    return ' '.join(re.findall(r'\w+', q.casefold()))

def answer(question, result=None):
    q = normalize(question)
    def has(*terms):
        return any(re.search(r'(?<!\w)' + re.escape(t) + r'(?!\w)', q) for t in terms)
    if not q:
        return 'Silakan ketik pertanyaan tentang kondisi persediaan.'
    if q in {'hai','halo','hello','hi','selamat pagi','selamat siang','selamat malam','selamat sore'}:
        return 'Halo! Saya StockWise Assistant. Saya bisa bantu menjelaskan status stok, risiko kekurangan bahan, kondisi gudang, pemasok, dan tindak lanjut dari analisis terakhir.'
    if has('terima kasih','makasih') and len(q.split()) <= 4:
        return 'Sama-sama! Kalau masih ada yang ingin dicek, langsung tanya saja.'
    fields = [(['reorder point','rop','batas pemesanan'],'reorder_point'),
              (['kebutuhan harian','permintaan harian','daily demand'],'daily_demand'),
              (['perubahan permintaan','tren permintaan'],'demand_change_pct'),
              (['lead time','waktu tunggu'],'lead_time_days'),
              (['utilisasi gudang','kapasitas gudang'],'warehouse_utilization_pct'),
              (['pemasok utama','supplier utama'],'main_supplier_available'),
              (['pemasok alternatif','pemasok cadangan','supplier alternatif'],'backup_supplier_available'),
              (['stok saat ini','stok aktual'],'current_stock')]
    matched = [(terms,key) for terms,key in fields if has(*terms)]
    if has('mengapa','kenapa','fungsi','tujuan','untuk apa','apa itu','pengertian','definisi') and (has('input','ditanyakan','diperlukan','digunakan','diisi','memasukkan','apa itu','definisi','pengertian','fungsi','tujuan','untuk apa')) and matched:
        return '\n\n'.join(WHY[key] for _,key in matched)
    if has('forward chaining','cara kerja ai','cara kerja sistem','metode','algoritma'):
        return 'StockWise mengubah input menjadi fakta, lalu mencocokkannya dengan 10 aturan IF–THEN. Dari aturan yang aktif, sistem menyusun status stok dan tindak lanjut. Saya hanya membantu menjelaskan hasilnya dalam bahasa yang lebih mudah dipahami.'
    if has('jumlah optimal','kuantitas optimal','eoq','berapa harus pesan','berapa ton harus dipesan','berapa jumlah pemesanan','berapa ton yang harus dipesan'):
        return 'StockWise belum menghitung jumlah pemesanan optimal. Sistem ini hanya mengevaluasi kondisi persediaan, belum menentukan berapa ton yang harus dipesan.'
    if result is None:
        return 'Belum ada hasil analisis. Buka **Analisis Persediaan**, isi datanya, lalu klik **Analisis Sekarang**. Setelah itu saya bisa menjawab sesuai kondisi stok yang sedang dicek.'
    d, f, m, mem = (result[k] for k in ('input','initial_facts','metrics','memory'))
    coverage = d['current_stock']/d['daily_demand']; lead = d['lead_time_days']
    gap=max(0,lead-coverage)
    pos = f'Stok saat ini **{num(d["current_stock"])} ton** dan reorder point **{num(d["reorder_point"])} ton**. ' + ('Stok sudah berada di bawah batas pemesanan ulang.' if f['stock_below_rop'] else 'Stok masih berada pada atau di atas batas pemesanan ulang.')
    cov = f'Cakupan stok saat ini sekitar **{num(coverage)} hari**. Lead time pemasok adalah **{num(lead)} hari**. '
    cov += (f'Artinya ada potensi selisih sekitar **{num(gap)} hari** sebelum pasokan datang, dengan asumsi kebutuhan harian tetap.' if gap else 'Menurut input saat ini, cakupan stok tidak lebih pendek dari lead time.')
    def actions(keys=None):
        items=[x for x in result['recommendations'] if keys is None or x['key'] in keys]
        return '\n'.join(f'- **{x["title"]}:** {x["detail"]}' for x in items) if items else 'Saat ini tidak ada tindak lanjut khusus yang dipicu oleh aturan. Tetap pantau perubahan stok dan pasokan.'
    def status_reason():
        status = result['status']
        reason = {'KRITIS':cov,'MENDESAK':pos+f' Lead time {num(lead)} hari juga melewati ambang prototipe {THRESHOLDS["lead_time_long_days"]} hari.', 'PERLU PENGADAAN':pos,'TERKENDALI':pos+' '+cov}[status]
        return f'**{display_status(result)}.** {reason}'
    if has('bagaimana agar','supaya aman','kembali aman','simulasi','what if','skenario','stok minimum','berapa stok','berapa ton agar','kebutuhan selama lead time'):
        s=stock_scenario(result)
        if not s:
            return status_reason()+' Untuk data saat ini, sistem tidak menghasilkan skenario tambahan dari fungsi simulasi internal.'
        return (f'Kalau stok dinaikkan secara hipotetis menjadi **{num(s["input"]["current_stock"])} ton**, dengan input lain tetap, '
                f'cakupan menjadi **{num(s["metrics"]["coverage_days"])} hari** dan status berubah menjadi **{display_status(s)}**. '
                'Ini hanya gambaran kecukupan stok, bukan rekomendasi jumlah pemesanan.')
    if has('aturan','inferensi','penelusuran','bagaimana kesimpulan','bagaimana status','how') or any(has(r['id'].lower()) for r in RULES):
        selected=[r for r in RULES if has(r['id'].lower())]
        if selected:
            return '\n\n'.join(f'**{r["id"]} — {r["name"]} ({"aktif" if r["id"] in result["fired_rules"] else "tidak aktif"}):** {r["because"]}.' for r in selected)
        trace=result['trace']
        return ('Urutan aturan yang aktif:\n'+'\n'.join(f'- **{x["rule_id"]}:** {x["reason"]}' for x in trace)+f'\n\nHasil akhirnya adalah **{display_status(result)}**.') if trace else 'Tidak ada aturan yang aktif pada data terakhir. '+status_reason()
    if has('pemasok','supplier','pasokan') and not has('status','kritis','stockout','kehabisan','cakupan','bertahan','berapa hari'):
        return ('Pemasok utama **'+('tersedia' if d['main_supplier_available'] else 'tidak tersedia')+'**, sedangkan pemasok alternatif **'+('tersedia' if d['backup_supplier_available'] else 'tidak tersedia')+'** menurut input terakhir.\n\n'+actions({'use_backup_supplier','supplier_escalation','confirm_main_supplier'}))
    if has('gudang','utilisasi','kapasitas'):
        return f'Utilisasi gudang saat ini **{num(d["warehouse_utilization_pct"])}%**. Ambang hampir penuh pada prototipe adalah di atas **{THRESHOLDS["warehouse_nearly_full_pct"]}%**. '+('Gudang sudah melewati ambang itu.' if f['warehouse_nearly_full'] else 'Gudang belum melewati ambang itu.')+'\n\n'+actions({'storage_review'})
    if has('permintaan','kebutuhan harian','demand') and not has('status','kritis','bertahan','cakupan','stockout','kehabisan'):
        return f'Kebutuhan harian **{num(d["daily_demand"])} ton/hari** dengan perubahan permintaan **{num(d["demand_change_pct"])}%**. '+('Model membaca adanya peningkatan permintaan.' if f['demand_increasing'] else 'Model tidak membaca adanya peningkatan permintaan.')+'\n\n'+actions({'large_order_review'})
    if has('rekomendasi','tindak lanjut','harus dilakukan','apa yang harus','tindakan','solusi','saran','pemesanan ulang','manajer'):
        return f'Berdasarkan status **{display_status(result)}**, berikut langkah yang bisa diperhatikan:\n\n'+actions()
    if has('status','kritis','aman','terkendali','perlu perhatian','mendesak','kesimpulan','hasil analisis'):
        return status_reason()
    if has('stockout','kehabisan','kekurangan','cakupan','coverage','bertahan','berapa hari','lead time','waktu tunggu','selisih'):
        return cov
    if has('rop','reorder point','batas pemesanan','stok saat ini','stok aktual'):
        return pos
    return 'Saya belum mengenali pertanyaan itu. Coba tanyakan tentang status stok, berapa hari stok bertahan, risiko kekurangan bahan, kondisi gudang, pemasok, atau langkah tindak lanjut.'
