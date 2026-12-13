"""Điều phối các giai đoạn offline, ghi lại metadata và kết quả."""
import json
import logging
import platform
import re
import time
import pandas as pd
from .nap import NguonCrossrefJson, NguonDoajCsv
from .lam_sach import lam_sach, thong_ke_lam_sach, BoGhepNguon
from .phan_tich import BoTraLoiCauHoi
from .bieu_do import NguoiVeBieuDo
from .mo_hinh import MoHinhDuBao
from .lop_co_so import DuLieuRongError
from .ror import ChiMucRor
from .lien_quan import danh_gia_lien_quan
from .nhay_cam import affiliation_day_du, nhay_cam, ve_nhay_cam

# Nhật ký ghi vào ket_qua/nhat_ky.log (chay.py cấu hình logging.basicConfig). Mỗi dòng có
# sẵn thời điểm (asctime), nên log "bắt đầu" ở đầu mỗi giai đoạn là đủ ghi thời điểm.
logger = logging.getLogger(__name__)


def run(config, phase):
    # config: đối tượng cấu hình đọc từ cau_hinh.yaml (config.values là dict, config.root là
    # thư mục gốc dự án). phase: tên giai đoạn chay.py nhận từ --giai-doan.
    root = config.root
    # Đo thời gian chạy để ghi vào tom_tat.json.
    start = time.monotonic()
    # mkdir(parents=True, exist_ok=True): chưa có thư mục thì tạo, có rồi thì bỏ qua.
    bdir = root / 'ket_qua/bang'; bdir.mkdir(parents=True, exist_ok=True)
    pdir = root / 'data/processed'; pdir.mkdir(parents=True, exist_ok=True)

    # ---- 1. Nạp và làm sạch ----
    logger.info('lam-sach: bắt đầu (giai đoạn gọi: %s)', phase)
    # Đọc mọi tệp JSON Crossref đã tải thành một bảng thô (mỗi dòng một bản ghi Crossref).
    raw = NguonCrossrefJson(root / 'data/raw/crossref_works').doc()
    # Làm phẳng, chuẩn hoá DOI/ISSN/ngày/tên tạp chí/abstract, bỏ DOI trùng (lam_sach.py).
    cleaned = lam_sach(raw)
    # Đếm số ô thiếu, bản ghi trùng, kiểu sai, ô đã chuẩn hoá để báo cáo.
    stats = thong_ke_lam_sach(raw, cleaned)
    logger.info('lam-sach: vào %d bản ghi Crossref, ra %d bài (mỗi DOI một dòng), '
                'loại %d (DOI sai dạng hoặc trùng)',
                len(raw), len(cleaned), len(raw) - len(cleaned))
    logger.info('lam-sach: thống kê khuyết tật %s', stats)

    # ---- 2. Lọc ----
    # Lọc năm: chỉ giữ năm nằm trong cấu hình (2019-2024). ~in_period là các dòng bị loại.
    in_period = cleaned.publication_year.isin(config.values['nam'])
    outside_period = int((~in_period).sum())
    # .copy() để bảng sau lọc là bảng riêng, gán cột mới không bị SettingWithCopyWarning.
    cleaned = cleaned.loc[in_period].copy()
    # Lọc chủ đề: notebook 1_1 thấy 61% bản ghi tải về không về học máy.
    out_of_topic = 0
    if config.values.get('loc_chu_de', True):
        # Từ khoá truy vấn gốc cộng từ khoá bổ sung rút ra khi đọc mẫu.
        words = config.values['crossref']['tu_khoa'] + config.values['crossref'].get(
            'tu_khoa_bosung_tu_mau', [])
        # Mỗi bài nhận cột lien_quan (True/False) và ly_do (khớp ở tiêu đề, abstract...).
        relevance = danh_gia_lien_quan(cleaned, words)
        relevance.ly_do.value_counts().rename_axis('ly_do').rename('so_bai').to_csv(
            bdir / 'b_ly_do_loc_chu_de.csv')
        out_of_topic = int((~relevance.lien_quan).sum())
        cleaned = cleaned.loc[relevance.lien_quan].copy()
    # Lọc bài rút: tiêu đề khớp mẫu regex trong cấu hình (vd "Retracted:"), không phân biệt
    # hoa thường. fillna('') để tiêu đề thiếu không làm str.contains trả NaN.
    retracted = cleaned.title.fillna('').str.contains(config.values['retraction_title_pattern'], case=False, regex=True)
    # Ghi danh sách bài bị loại để kiểm tra tay.
    cleaned.loc[retracted, ['doi', 'title', 'publication_year']].to_csv(
        bdir / 'b_loai_tieu_de_rut_bai.csv', index=False)
    explicit_retractions = int(retracted.sum())
    cleaned = cleaned.loc[~retracted].copy()
    # Lọc xong mà rỗng thì dừng sớm với lỗi riêng, thay vì để bước sau lỗi khó hiểu.
    if cleaned.empty:
        raise DuLieuRongError('Không còn bài sau lọc năm và tiêu đề rút bài')
    # Số bài bị loại ở từng bước, ghi ra bảng và tom_tat.json.
    filter_counts = {'loai_nam_ngoai_pham_vi': outside_period,
                     'loai_ngoai_chu_de': out_of_topic,
                     'loai_tieu_de_rut_bai': explicit_retractions,
                     'giu': len(cleaned)}
    pd.Series(filter_counts, name='so_bai').rename_axis('ly_do').to_csv(bdir / 'b_ly_do_loc.csv')
    so_truoc_loc = len(cleaned) + outside_period + out_of_topic + explicit_retractions
    logger.info('loc: vào %d bài, ra %d bài, loại %d: ngoài năm %d, ngoài chủ đề %d, '
                'tiêu đề rút bài %d', so_truoc_loc, len(cleaned), so_truoc_loc - len(cleaned),
                outside_period, out_of_topic, explicit_retractions)
    # Năm chỉ tải được một phần (2024: 31/192 trang): giữ dòng, đánh cờ.
    partial_years = config.values.get('nam_chua_du_lieu') or []
    cleaned['nam_chua_du'] = cleaned.publication_year.isin(partial_years)
    logger.info('loc: %d bài thuộc năm chưa đủ dữ liệu %s (giữ lại, đánh cờ nam_chua_du)',
                int(cleaned['nam_chua_du'].sum()), partial_years)

    # ---- 3. Bổ sung quốc gia bằng ROR ----
    # Chỉ chạy khi đã tải bản ROR; không có thì giữ quốc gia lấy từ tên nước trong affiliation.
    ror_path = root / 'data/external/ror-v2.16.zip'
    if ror_path.exists():
        ror = ChiMucRor(ror_path)
        # enrich trả mỗi DOI một dòng; set_index('doi') để tra theo DOI ở bước dưới.
        mapped = ror.enrich(raw, cleaned).set_index('doi')
        # map theo DOI: gán cột của bảng ROR vào đúng bài, không phụ thuộc thứ tự dòng.
        for col in ['country_before', 'country_after_ror', 'country_codes', 'ror_id_match',
                    'ror_name_match', 'place_match']:
            cleaned[col] = cleaned.doi.map(mapped[col])
        # ROR đổi country_codes nên tính lại số nước và cờ hợp tác quốc tế (từ 2 nước trở lên).
        # Bài chưa rõ quốc gia để None, không coi là "trong nước".
        cleaned['num_countries'] = cleaned.country_codes.map(lambda x: len(x.split('|')) if x else None)
        cleaned['is_international'] = cleaned.num_countries.map(lambda x: x > 1 if pd.notna(x) else None)
        # Ba cờ: có quốc gia trước ROR, sau ROR, sau cùng (cộng thêm trường place).
        cleaned['has_country_before'] = cleaned.country_before.ne('')
        cleaned['has_country_after_ror'] = cleaned.country_after_ror.ne('')
        cleaned['has_country_final'] = cleaned.country_codes.ne('')
        # Bảng kiểm tra: tỷ lệ bài chưa rõ quốc gia theo năm và theo tạp chí, để biết thiếu
        # quốc gia có dồn vào năm/tạp chí nào không (thiếu không ngẫu nhiên làm lệch kết quả).
        for col in ['publication_year', 'journal_title']:
            audit = cleaned.groupby(col, dropna=False).agg(
                so_bai=('doi', 'size'), truoc=('has_country_before', 'sum'),
                sau_ror=('has_country_after_ror', 'sum'), sau_cung=('has_country_final', 'sum'))
            audit['khong_ro'] = audit.so_bai - audit.sau_cung
            audit['ty_le_khong_ro'] = audit.khong_ro / audit.so_bai
            audit.sort_values('so_bai', ascending=False).to_csv(bdir / f'b_quoc_gia_thieu_theo_{col}.csv')
        logger.info('ror: %d bài; có quốc gia trước ROR %d, sau ROR %d, sau cùng %d',
                    len(cleaned), int(cleaned.has_country_before.sum()),
                    int(cleaned.has_country_after_ror.sum()), int(cleaned.has_country_final.sum()))
    else:
        logger.warning('ror: không có %s, bỏ qua bước bổ sung quốc gia', ror_path.name)
    # Cờ "mọi tác giả đều có affiliation", dùng cho phân tích độ nhạy.
    cleaned['affiliation_tat_ca_tac_gia'] = affiliation_day_du(raw, cleaned)

    # ---- 4. Ghép DOAJ và phân tích ----
    doaj = NguonDoajCsv(root / 'data/external/doaj_journals.csv').doc()
    # Khớp ISSN với DOAJ để biết tạp chí OA hay không, có thu APC hay không.
    # enriched: bảng bài thêm cột DOAJ; journals: bảng tạp chí DOAJ.
    enriched, journals = BoGhepNguon(doaj).ghep(cleaned)
    logger.info('doaj: vào %d bài, %d tạp chí DOAJ; ra %d bài, trạng thái %s', len(cleaned),
                len(doaj), len(enriched), enriched['apc_status'].value_counts().to_dict())
    # wc: bảng (bài × quốc gia); tables: [b1, b2, b3, b4] trả lời câu hỏi.
    enriched, wc, tables = BoTraLoiCauHoi().tao_bang(enriched)
    # So sánh kết quả khi chỉ giữ bài/tạp chí có affiliation đầy đủ.
    sensitivity_summary, sensitivity_trends, panel = nhay_cam(enriched, wc, config, bdir)
    # index=False: không ghi cột số thứ tự của DataFrame vào CSV.
    enriched.to_csv(pdir / 'works_enriched.csv', index=False)
    cleaned.to_csv(pdir / 'works.csv', index=False)
    wc.to_csv(pdir / 'work_country.csv', index=False)
    # Xếp hạng quốc gia trong từng năm (method='min': đồng hạng lấy hạng nhỏ nhất).
    if not wc.empty:
        year_rank = wc.groupby(['publication_year', 'country_code']).doi.nunique().reset_index(name='full')
        year_rank['rank'] = year_rank.groupby('publication_year')['full'].rank(method='min', ascending=False)
        year_rank.to_csv(bdir / 'b_nhay_cam_top10_tung_nam.csv', index=False)
    # Tách số tiền APC từ chuỗi DOAJ dạng "1500 USD; 1200 EUR": mỗi cặp (số, mã tiền tệ
    # 3 chữ hoa) thành một dòng. Không đổi tiền tệ nên tính trung vị theo từng đơn vị.
    apc_rows = []
    for row in enriched.to_dict('records'):
        for amount, currency in re.findall(r'(\d+(?:[.,]\d+)?)\s+([A-Z]{3})', str(row['apc_amount_raw'])):
            apc_rows.append({'doi': row['doi'], 'country_group': row['country_group'],
                             'currency': currency, 'amount': float(amount.replace(',', '.'))})
    apc = pd.DataFrame(apc_rows)
    if not apc.empty:
        apc.groupby(['country_group', 'currency']).amount.agg(['count', 'median']).reset_index().to_csv(
            bdir / 'b_apc_theo_don_vi.csv', index=False)
    journals.to_csv(pdir / 'journal_lookup.csv', index=False)
    print('[xong] lam-sach')
    logger.info('phan-tich: bắt đầu, vào %d bài, %d dòng (bài × quốc gia)', len(enriched), len(wc))
    # Ghi bốn bảng trả lời câu hỏi; zip ghép từng bảng với tên tệp của nó.
    names = ['b1_san_luong_quoc_gia.csv', 'b2_xu_huong_oa_theo_nam.csv',
             'b3_co_cau_oa_theo_nhom_quoc_gia.csv', 'b4_trich_dan_theo_hinh_thuc.csv']
    for t, name in zip(tables, names):
        t.to_csv(bdir / name, index=False)
    print('[xong] phan-tich')
    logger.info('phan-tich: ra %d bảng: %s', len(names), ', '.join(names))

    # ---- 5. Vẽ hình ----
    # Chỉ vẽ khi gọi bieu-do hoặc tat-ca. Đường dẫn ghi tương đối so với thư mục gốc.
    figures = []
    if phase in ['bieu-do', 'tat-ca']:
        logger.info('bieu-do: bắt đầu, vào %d bảng', len(tables))
        paths = NguoiVeBieuDo().ve(*tables, root / 'ket_qua/hinh')
        figures = [str(p.relative_to(root)) for p in paths]
        extra = root / 'ket_qua/hinh/h5_nhay_cam_affiliation.png'
        ve_nhay_cam(sensitivity_trends, extra, config.values['plot']['dpi'])
        figures.append(str(extra.relative_to(root)))
        print('[xong] bieu-do')
        logger.info('bieu-do: ra %d hình: %s', len(figures), ', '.join(figures))
    if phase == 'mo-hinh':  # ngoài phạm vi đề (mục 2.2), chỉ chạy khi gọi riêng
        logger.info('mo-hinh: bắt đầu, vào %d bài', len(enriched))
        MoHinhDuBao(config).chay(enriched, bdir)
        print('[xong] mo-hinh')

    # ---- 6. Ghi tom_tat.json ----
    # Đọc metadata lúc tải (thời điểm, URL, số bản ghi) của từng nguồn, nếu có.
    metadata = {}
    for name in ['crossref_metadata', 'doaj_metadata', 'ror_metadata']:
        path = root / 'data/external' / (name + '.json')
        if path.exists():
            metadata[name] = json.loads(path.read_text(encoding='utf-8'))
    # int(...): số kiểu NumPy không ghi được ra JSON nên đổi sang int của Python.
    summary = {'nhom': config.values['nhom'], 'thanh_vien': config.values['thanh_vien'],
               'cau_hoi': 'Quốc gia, hợp tác và trích dẫn theo DOAJ/APC trong mẫu truy vấn machine learning',
               'nguon_du_lieu': metadata, 'so_dong_tho': len(raw), 'so_dong_sach': len(enriched),
               'thong_ke_lam_sach': stats,
               'loai_nam_ngoai_pham_vi': outside_period,
               'loai_tieu_de_rut_bai': explicit_retractions,
               'so_bai_nam_chua_du': int(enriched['nam_chua_du'].sum()),
               'ket_qua': BoTraLoiCauHoi().tra_loi(enriched), 'hinh': figures,
               'quoc_gia_truoc_ror': int(enriched['has_country_before'].sum()) if 'has_country_before' in enriched else None,
               'quoc_gia_sau_ror': int(enriched['has_country_after_ror'].sum()) if 'has_country_after_ror' in enriched else None,
               'quoc_gia_sau_cung': int(enriched['has_country_final'].sum()) if 'has_country_final' in enriched else None,
               'ly_do_loc': filter_counts,
               'nhay_cam_affiliation': {'cau_hinh': config.values['phan_tich_nhay_cam'],
                   'so_tap_chi_panel_co_dinh': len(panel), 'tap_chi_panel_co_dinh': panel,
                   # NaN không hợp lệ trong JSON: đổi thành None (ghi ra null).
                   'mau_so_theo_nam': sensitivity_summary.astype(object).where(pd.notna(sensitivity_summary), None).to_dict('records')},
               'bang': [str((bdir / n).relative_to(root)) for n in names], 'seed': config.seed,
               'phien_ban_python': platform.python_version(), 'thoi_gian_chay_giay': time.monotonic() - start}
    # ensure_ascii=False: giữ tiếng Việt có dấu thay vì \uXXXX.
    (root / 'ket_qua/tom_tat.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding='utf-8')
    logger.info('tom_tat: ghi ket_qua/tom_tat.json, tổng thời gian %.1f giây',
                summary['thoi_gian_chay_giay'])
