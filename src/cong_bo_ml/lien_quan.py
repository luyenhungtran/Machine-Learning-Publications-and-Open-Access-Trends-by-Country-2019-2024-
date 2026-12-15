"""Lọc liên quan có ghi lý do, không suy luận từ tên tác giả."""
from __future__ import annotations

import re

import pandas as pd


def danh_gia_lien_quan(df: pd.DataFrame, words: list[str]) -> pd.DataFrame:
    """Đánh giá bài báo có khớp từ khoá học máy trên tiêu đề, tóm tắt hoặc chủ đề.

    Tham so:
        df: bảng bài báo có các cột ``title``, ``abstract``, ``subject``.
        words: danh sách cụm từ khoá cần khớp (không phân biệt hoa thường).

    Tra ve:
        Bảng cùng chỉ số với ``df``, gồm hai cột ``lien_quan`` (bool) và ``ly_do`` (str).
    """
    pattern = '|'.join(re.escape(w) for w in words)
    title = df.title.fillna('').astype(str)
    abstract = df.abstract.fillna('').astype(str)
    subject = df.subject.fillna('').astype(str)
    in_title = title.str.contains(pattern, case=False, regex=True)
    # Ưu tiên tiêu đề. Không tìm lại trong các abstract dài nếu đã khớp.
    in_abstract = pd.Series(False, index=df.index)
    in_abstract.loc[~in_title] = abstract[~in_title].str.contains(pattern, case=False)
    in_subject = subject.str.contains(pattern, case=False)
    reasons = pd.Series('loai_khong_khop_tu_khoa', index=df.index)
    no_text = (
        title.str.strip().eq('')
        & abstract.str.strip().eq('')
        & subject.isin(['', '[]', 'null'])
    )
    reasons.loc[no_text] = 'loai_thieu_ca_ba_truong'
    reasons.loc[in_subject] = 'giu_subject'
    reasons.loc[in_abstract] = 'giu_abstract'
    reasons.loc[in_title] = 'giu_title'
    return pd.DataFrame(
        {'lien_quan': in_title | in_abstract | in_subject, 'ly_do': reasons},
        index=df.index,
    )
