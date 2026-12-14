"""Lọc liên quan có ghi lý do, không suy luận từ tên tác giả."""
import re
import pandas as pd


def danh_gia_lien_quan(df, words):
    """Gán cờ chủ đề và lý do khớp theo thứ tự tiêu đề, tóm tắt và chủ đề."""
    pattern = re.compile('|'.join(re.escape(w) for w in words), re.IGNORECASE)
    ascii_only = all(word.isascii() for word in words)
    keywords = tuple(word.lower() for word in words)

    def khop(text):
        """Tìm chuỗi con ASCII nhanh, giữ nguyên cách khớp Unicode của re.IGNORECASE."""
        if ascii_only and text.isascii() and keywords:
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
               & subject.isin(['', '[]', 'null']))
    reasons.loc[no_text] = 'loai_thieu_ca_ba_truong'
    reasons.loc[in_subject] = 'giu_subject'
    reasons.loc[in_abstract] = 'giu_abstract'
    reasons.loc[in_title] = 'giu_title'
    return pd.DataFrame({'lien_quan': in_title | in_abstract | in_subject,
                         'ly_do': reasons}, index=df.index)
