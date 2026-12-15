"""Lọc liên quan có ghi lý do, không suy luận từ tên tác giả."""
import re

import pandas as pd

LY_DO_RONG = ['', '[]', 'null']  # cột subject rỗng sau khi lưu JSON


def danh_gia_lien_quan(df: pd.DataFrame, words: list[str]) -> pd.DataFrame:
    """Đánh dấu bài có liên quan học máy theo từ khóa, kèm lý do giữ hoặc loại.

    Tìm từ khóa (không phân biệt hoa thường) trong title, rồi abstract, rồi subject.
    Lý do theo ưu tiên: giu_title > giu_abstract > giu_subject > loai_thieu_ca_ba_truong
    > loai_khong_khop_tu_khoa.

    Tham so:
        df: bảng bài có các cột title, abstract, subject.
        words: danh sách từ khóa (crossref.tu_khoa trong cau_hinh.yaml).

    Tra ve:
        Bảng cùng chỉ số với df, hai cột: lien_quan (bool) và ly_do (chuỗi).
    """
    pattern = re.compile('|'.join(re.escape(w) for w in words), re.IGNORECASE)
    ascii_only = all(word.isascii() for word in words)
    keywords = tuple(word.lower() for word in words)

    def khop(text: str) -> bool:
        """Có từ khóa trong text không. Chuỗi ASCII dùng tìm chuỗi con (nhanh hơn regex);
        chuỗi có ký tự khác giữ cách khớp Unicode của re.IGNORECASE."""
        if ascii_only and keywords and text.isascii():
            lower = text.lower()
            return any(word in lower for word in keywords)
        return pattern.search(text) is not None

    title = df.title.fillna('').astype(str)
    abstract = df.abstract.fillna('').astype(str)
    subject = df.subject.fillna('').astype(str)
    in_title = title.map(khop).astype(bool)
    # Ưu tiên tiêu đề. Không tìm lại trong các abstract dài nếu đã khớp.
    in_abstract = pd.Series(False, index=df.index)
    in_abstract.loc[~in_title] = abstract[~in_title].map(khop).astype(bool)
    in_subject = subject.map(khop).astype(bool)
    reasons = pd.Series('loai_khong_khop_tu_khoa', index=df.index)
    no_text = (title.str.strip().eq('') & abstract.str.strip().eq('')
               & subject.isin(LY_DO_RONG))
    reasons.loc[no_text] = 'loai_thieu_ca_ba_truong'
    reasons.loc[in_subject] = 'giu_subject'
    reasons.loc[in_abstract] = 'giu_abstract'
    reasons.loc[in_title] = 'giu_title'
    return pd.DataFrame({'lien_quan': in_title | in_abstract | in_subject, 'ly_do': reasons},
                        index=df.index)
