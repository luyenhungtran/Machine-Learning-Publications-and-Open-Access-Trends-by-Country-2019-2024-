"""Tái tạo hai notebook từ kết quả hiện có. Chạy tat-ca trước rồi nbconvert --execute."""
from pathlib import Path
import json
import pandas as pd
import nbformat as nb

R = Path(__file__).resolve().parent
S = json.loads((R / 'ket_qua/tom_tat.json').read_text(encoding='utf-8'))
X = pd.read_csv(R / 'data/processed/works_enriched.csv')
B = R / 'ket_qua/bang'
B1 = pd.read_csv(B / 'b1_san_luong_quoc_gia.csv')
B3 = pd.read_csv(B / 'b3_co_cau_oa_theo_nhom_quoc_gia.csv')
B4 = pd.read_csv(B / 'b4_trich_dan_theo_hinh_thuc.csv')
M = pd.read_csv(B / 'b_ket_qua_mo_hinh.csv')
N = len(X)
cols = X.apc_status.value_counts().to_dict()
rank = B1.iloc[0]
model_a = M.query("variant=='A' and model=='logistic'").iloc[0]
model_b = M.query("variant=='B' and model=='logistic'").iloc[0]
byyear = pd.read_csv(B / 'b_quoc_gia_thieu_theo_publication_year.csv').set_index('publication_year')
sens = pd.read_csv(B/'b_nhay_cam_affiliation_mau_so.csv')
trend = pd.read_csv(B/'b_nhay_cam_affiliation_quoc_gia.csv')
missing_years = sens.query("tap == 'tap_chi_nam_day_du' and so_doi == 0").nam.tolist()
china = trend[trend.country_code.eq('CHN')].set_index(['tap', 'nam'])
def describe_change(cohort):
    start, end = china.loc[(cohort, 2022)], china.loc[(cohort, 2024)]
    if pd.isna(start.fractional_share) or pd.isna(end.fractional_share):
        return 'không đủ mẫu ở cả hai năm'
    change = (end.fractional_share - start.fractional_share) * 100
    return (f'{start.fractional_share:.1%} → {end.fractional_share:.1%} '
            f'({change:+.1f} điểm phần trăm; số DOI biết nước '
            f'{int(start.so_doi_biet_quoc_gia):,} → {int(end.so_doi_biet_quoc_gia):,})')
md, code = nb.v4.new_markdown_cell, nb.v4.new_code_cell
setup = code('''from pathlib import Path
import json, sys
import pandas as pd
from IPython.display import display, Image
ROOT = Path.cwd().parent if Path.cwd().name == 'notebooks' else Path.cwd()
sys.path.insert(0, str(ROOT / 'src'))
import cong_bo_ml as cb
summary = json.loads((ROOT / 'ket_qua/tom_tat.json').read_text(encoding='utf-8'))
df = pd.read_csv(ROOT / 'data/processed/works_enriched.csv')
BANG = ROOT / 'ket_qua/bang'
''')
a = nb.v4.new_notebook(cells=[
 md('# 1. Khảo sát và chất lượng dữ liệu — Nhóm 08\nCrossref, DOAJ và ROR: snapshot thực; không lấy mẫu ngẫu nhiên trong toàn ngành.'), setup,
 md('## Nguồn, cấu trúc và phạm vi'),
 code('''raw = cb.nap_du_lieu(ROOT/'data/raw/crossref_works')
doaj = pd.read_csv(ROOT/'data/external/doaj_journals.csv', dtype=str)
print('Crossref:', raw.shape, '; DOAJ:', doaj.shape, '; phân tích:', df.shape)
display(pd.DataFrame(summary['nguon_du_lieu']['crossref_metadata']['years']).T)
print('ROR:', summary['nguon_du_lieu']['ror_metadata'])
display(raw[['DOI','title','author']].head(3))'''),
 md(f"## Lọc theo năm và tiêu đề rút bài\nSau truy vấn Crossref `machine learning`, bỏ bước lọc từ khóa lần hai. Trong {S['so_dong_tho']:,} bản gốc, loại {S['loai_nam_ngoai_pham_vi']:,} bản ngoài giai đoạn theo năm chuẩn hóa và {S['loai_tieu_de_rut_bai']:,} bản khớp quy tắc nhận diện rút bài theo tiêu đề. Còn {N:,} DOI để phân tích.\n\nĐánh giá bộ lọc từ khóa trước đây được lưu trong `danh_gia_mau_loc.md`."),
 code('''display(pd.read_csv(BANG/'b_ly_do_loc.csv'))
display(pd.read_csv(BANG/'b_loai_tieu_de_rut_bai.csv').head())'''),
 md(f"## Quốc gia và thiếu dữ liệu\nTrên cùng {N:,} DOI cuối, phương pháp cũ xác định {S['quoc_gia_truoc_ror']:,} ({S['quoc_gia_truoc_ror']/N:.1%}); cộng ROR ID/tên chính xác, không mơ hồ đạt {S['quoc_gia_sau_ror']:,} ({S['quoc_gia_sau_ror']/N:.1%}); cộng `place` được {S['quoc_gia_sau_cung']:,} ({S['quoc_gia_sau_cung']/N:.1%}). ROR là snapshot hiện tại; tên khớp không bảo đảm danh tính tổ chức hay địa điểm đúng tại năm công bố. Năm 2019 thiếu {byyear.loc[2019,'ty_le_khong_ro']:.1%}, năm 2024 thiếu {byyear.loc[2024,'ty_le_khong_ro']:.1%}; đây là khác biệt độ bao phủ quan sát, không phải thay đổi thực tế về địa lý. Các tạp chí có tỷ lệ thiếu rất khác nhau."),
 code('''display(pd.read_csv(BANG/'b_quoc_gia_thieu_theo_publication_year.csv'))
display(pd.read_csv(BANG/'b_quoc_gia_thieu_theo_journal_title.csv').head(15))
display(df[['publication_year','citation_count','reference_count','num_countries']].isna().sum())
display(df.apc_status.value_counts())'''),
 md('## Các quyết định\nDOI một dòng sau khử trùng. ROR chỉ chấp nhận ID hoặc tên hiển thị chính xác dài từ 15 ký tự và không đa nghĩa theo quốc gia; không suy địa chỉ từ tên tác giả. Bản không khớp DOAJ không đồng nghĩa đóng. Bản bị gắn rút bài bởi title không khẳng định rằng mọi bài rút khác đã được phát hiện.'),
 code("display(Image(filename=str(ROOT/'ket_qua/hinh/h1_top10_quoc_gia.png')))"),
])
b = nb.v4.new_notebook(cells=[
 md('# 2. Phân tích và đánh giá — Nhóm 08\n## A. Câu hỏi và phương pháp\nPhân bố quốc gia, hợp tác và trích dẫn trong mẫu kết quả truy vấn `machine learning` theo nhóm DOAJ/APC hiện tại. Full đếm mỗi nước một lần. Fractional chia 1/n nước xác định. Mẫu chịu ảnh hưởng của thứ tự ưu tiên và trần tải theo năm của Crossref. Độ bao phủ quốc gia thay đổi theo nguồn và thời gian.'), setup,
 md(f"## B. Hồi 1 — Sản lượng\n**Câu hỏi:** quốc gia dẫn đầu trong mẫu? **Phương pháp:** full và fractional trên DOI có quốc gia, top 10 cố định toàn kỳ. **Kết quả:** {rank.country_name} có {int(rank.full):,} lượt full và {rank.fractional:,.1f} fractional; CR5 full {rank.CR5_full:.1%}, CR10 full {rank.CR10_full:.1%} tính trên tổng lượt gán quốc gia. {S['ket_qua']['so_bai_hop_tac_quoc_te']:,}/{S['quoc_gia_sau_cung']:,} bài có ít nhất hai quốc gia xác định. **Diễn giải:** có tập trung trong phần quan sát được. **Giới hạn:** {N-S['quoc_gia_sau_cung']:,}/{N:,} không có nước; quốc gia khác có thể bị thiếu ngay trong bài đã nhận diện. Không diễn giải tăng trưởng thực tế theo năm từ cache sắp theo relevance. **Tạm kết:** phân bố của mẫu, không phải bảng xếp hạng ngành."),
 code("""display(pd.read_csv(BANG/'b1_san_luong_quoc_gia.csv').head(15))
display(Image(filename=str(ROOT/'ket_qua/hinh/h1_top10_quoc_gia.png')))"""),
 md(f"""### Độ nhạy Act I — affiliation đầy đủ
**Câu hỏi:** chiều biến động tỷ trọng quốc gia có còn trong các tạp chí–năm ghi địa chỉ đầy đủ hơn? **Phương pháp:** bài đầy đủ khi mọi tác giả có ít nhất một affiliation; chọn từng tạp chí–năm có ít nhất 30 DOI và ≥80% bài đầy đủ. Sau đó so sánh toàn mẫu, tập đạt ngưỡng thay đổi theo năm và panel cố định 2022–2024 gồm {S['nhay_cam_affiliation']['so_tap_chi_panel_co_dinh']} tạp chí cùng đạt ngưỡng cả ba năm. Fractional share là tổng trọng số quốc gia chia số DOI xác định được ≥1 nước trong từng tập/năm. Các DOI không xác định được nước không được coi là zero cho một nước.

**Kết quả:** ví dụ tỷ trọng Trung Quốc 2022→2024 trong toàn mẫu: {describe_change('toan_bo')}; trong tập tạp chí–năm đạt ngưỡng: {describe_change('tap_chi_nam_day_du')}; trong panel cố định: {describe_change('tap_chi_co_dinh')}. Các năm không có cặp tạp chí–năm đủ điều kiện: {missing_years or 'không có'}. Bảng và hình dưới ghi mẫu số hàng năm; các khoảng trống là không có mẫu, không phải tỷ lệ 0.

**Giới hạn:** panel chỉ gồm một số ít tạp chí và 2022–2024 được chọn thăm dò. Ngay cả khi có affiliation, mã quốc gia vẫn có thể bị thiếu. Tỷ lệ biết quốc gia, chủ đề và thành phần tạp chí có thể thay đổi theo năm."""),
 code("""sample_sizes = pd.read_csv(BANG/'b_nhay_cam_affiliation_mau_so.csv')
country_sensitivity = pd.read_csv(BANG/'b_nhay_cam_affiliation_quoc_gia.csv')
display(sample_sizes)
display(country_sensitivity[country_sensitivity.country_code.isin(['CHN','USA'])])
display(pd.read_csv(BANG/'b_nhay_cam_affiliation_panel.csv'))
display(Image(filename=str(ROOT/'ket_qua/hinh/h5_nhay_cam_affiliation.png')))"""),
 md(f"## C. Hồi 2 — DOAJ/APC\n**Câu hỏi:** các nhóm xuất bản có cỡ mẫu và phân bố nào? **Phương pháp:** ghép ISSN đơn nghĩa, phân nhóm snapshot. **Kết quả:** có APC {cols.get('DOAJ_APC_YES',0):,}, không APC {cols.get('DOAJ_APC_NO',0):,}, chưa rõ {cols.get('DOAJ_APC_UNKNOWN',0):,}, không ghép {cols.get('NOT_MATCHED_DOAJ',0):,}; mẫu b2 và b3 đều {N:,} DOI. **Diễn giải:** không ghép chiếm phần lớn và không có nghĩa tạp chí đóng. **Giới hạn:** {int(B3.duoi_30.sum())} ô ở b3 có n < 30 và không đủ để so sánh. APC là chính sách journal hiện tại, không phải số tiền bài đã trả, không khẳng định Diamond OA. **Tạm kết:** phân tích tỷ lệ có tính mô tả."),
 code("""display(pd.read_csv(BANG/'b2_xu_huong_oa_theo_nam.csv'))
display(pd.read_csv(BANG/'b3_co_cau_oa_theo_nhom_quoc_gia.csv'))
display(Image(filename=str(ROOT/'ket_qua/hinh/h2_xu_huong_oa_2019_2024.png')))
display(Image(filename=str(ROOT/'ket_qua/hinh/h3_co_cau_oa_top10_vs_con_lai.png')))"""),
 md(f"## D. Hồi 3 — Trích dẫn\n**Câu hỏi:** citation theo năm và trạng thái khác nhau thế nào? **Phương pháp:** trung vị, Q1–Q3 và ngưỡng phân vị 80% trong năm; đồng hạng có thể làm tỷ lệ vượt 20%. **Kết quả:** b4 có {len(B4)} nhóm được quan sát, tổng {int(B4.n.sum()):,} bài, {int((B4.n<30).sum())} ô có n < 30. **Diễn giải:** các mức trong bảng mô tả chứ không giải thích nguyên nhân. **Giới hạn:** tuổi công bố, chủ đề, nhà xuất bản, missingness và chính sách snapshot gây nhiễu. **Tạm kết:** không chứng minh APC gây thay đổi citation."),
 code("""display(pd.read_csv(BANG/'b4_trich_dan_theo_hinh_thuc.csv'))
display(Image(filename=str(ROOT/'ket_qua/hinh/h4_trich_dan_theo_hinh_thuc.png')))"""),
 md(f"## E. Mô hình hồi cứu\nTrain 2019–2022 có {int(model_a.train_n):,} DOI, test 2023–2024 có {int(model_a.test_n):,} DOI, trong đó {int(model_a.tp+model_a.fn):,} dương và {int(model_a.tn+model_a.fp):,} âm; không trùng DOI. Logistic A F1={model_a.f1:.3f}, AUC={model_a.roc_auc:.3f}; B thêm DOAJ/APC F1={model_b.f1:.3f}, AUC={model_b.roc_auc:.3f}. Chênh lệch không được xem là quan hệ nhân quả, chưa có khoảng tin cậy hoặc so sánh có ý nghĩa thống kê. Nhãn trích dẫn và top10 quốc gia dùng thông tin toàn kỳ: đây là phân tích hồi cứu, không phải dự báo có thể triển khai ở thời điểm xuất bản."),
 code("""display(pd.read_csv(BANG/'b_ket_qua_mo_hinh.csv'))
display(pd.read_csv(BANG/'b_tam_quan_trong.csv').sort_values('f1_decrease', ascending=False))"""),
 md(f"## F. Bảy câu trả lời, giới hạn và hướng phát triển\n1. Dẫn đầu trong mẫu: {rank.country_name}, {int(rank.full):,} lượt full.\n2. CR5 full {rank.CR5_full:.1%}, mẫu số là tổng lượt gán nước.\n3. Hợp tác quốc tế quan sát được ở {S['ket_qua']['so_bai_hop_tac_quoc_te']:,} DOI, nhưng phần lớn DOI không có nước xác định.\n4. Snapshot có {cols.get('DOAJ_APC_YES',0):,} DOI APC, {cols.get('DOAJ_APC_NO',0):,} DOI không APC và {cols.get('NOT_MATCHED_DOAJ',0):,} DOI không ghép.\n5. Citation biến thiên theo năm và nhóm; không chứng minh tác động APC.\n6. Mô hình A/B cung cấp kiểm thử hồi cứu, chênh lệch logistic F1 {model_b.f1-model_a.f1:+.3f}; không có chứng cứ nhân quả.\n7. Không thể kết luận về toàn ngành, ai đã trả APC, Diamond OA hoặc nguyên nhân khác biệt citation.\n\n**Threats to validity:** thứ tự ưu tiên và trần tải Crossref, bản ghi ngoài chủ đề, thiếu quốc gia có cấu trúc theo năm/tạp chí, tên ROR có thể không tương ứng địa điểm thực, retraction chỉ phát hiện khi có tiền tố title, DOAJ và citation là snapshot. **Future work:** gán nhãn độc lập trên tập mù có abstract/full text, dùng tên ROR có ràng buộc địa chỉ và dữ liệu lịch sử, kiểm tra độ nhạy theo nhà xuất bản/ngày, đánh giá bất định và các nhóm dưới 30."),
])
for name, obj in [('1.0-khao-sat-ban-dau.ipynb', a), ('2.0-phan-tich-va-danh-gia.ipynb', b)]:
    obj.metadata['kernelspec'] = {'display_name': 'Python 3', 'language': 'python', 'name': 'python3'}
    nb.write(obj, R / 'notebooks' / name)
