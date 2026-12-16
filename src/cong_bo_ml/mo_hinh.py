"""Phần mở rộng tùy chọn: dự báo hồi cứu bài thuộc nhóm trích dẫn cao.

Chỉ chạy khi model.bat: true trong cau_hinh.yaml (mặc định tắt). Chia theo thời gian
(train các năm cũ, test các năm mới), không dùng số trích dẫn làm biến đầu vào. Hai biến
thể: A không có trạng thái DOAJ/APC, B thêm apc_status, để xem APC có thêm thông tin không.
Kết quả là mô tả khả năng dự báo, không phải quan hệ nhân quả.
"""
import logging
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, confusion_matrix, f1_score, precision_score,
                             recall_score, roc_auc_score)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from .lop_co_so import DuLieuRongError, LoiDuAn

logger = logging.getLogger(__name__)

COT_PHAN_LOAI = ['country_group', 'is_international']
COT_SO = ['num_countries', 'author_count', 'reference_count']


class MoHinhDuBao:
    """Huấn luyện biến thể A/B theo năm; bước tiền xử lý chỉ fit trên tập train."""

    def __init__(self, config: Any) -> None:
        """Giữ cấu hình (khóa model: năm train/test, số cây, phân vị nhãn) và seed.

        Tham so:
            config: CauHinh.
        """
        self.config = config
        self.cfg = config.values['model']

    def _chia_mau(self, df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
        """Gán nhãn theo từng năm rồi tách train/test theo năm.

        Nhãn target = 1 nếu số trích dẫn >= phân vị top_quantile của cùng năm.

        Tra ve:
            (train, test).

        Ngoai le:
            DuLieuRongError: thiếu năm hoặc tập train chỉ có một lớp.
            LoiDuAn: DOI trùng, hoặc train và test chồng lấn.
        """
        d = df.dropna(subset=['citation_count', 'publication_year']).copy()
        nguong = d.groupby('publication_year').citation_count.transform(
            lambda x: x.quantile(self.cfg['top_quantile']))
        d['target'] = (d.citation_count >= nguong).astype(int)
        # Chuẩn hóa bool/NA một lần, dùng chung cho cả hai biến thể.
        for col in COT_PHAN_LOAI + ['apc_status']:
            d[col] = d[col].astype('string').fillna('unknown').astype(object)
        train = d[d.publication_year.isin(self.cfg['train_years'])]
        test = d[d.publication_year.isin(self.cfg['test_years'])]
        if train.empty or test.empty or train.target.nunique() < 2:
            raise DuLieuRongError('Không đủ năm hoặc lớp cho huấn luyện và kiểm thử')
        if not d.doi.is_unique or train.doi.isin(test.doi).any():
            raise LoiDuAn('DOI trùng hoặc các năm train và test bị chồng lấn')
        return train, test

    def _cac_mo_hinh(self) -> dict[str, Any]:
        """Ba bộ phân loại mới: mốc so sánh (dummy), logistic, random forest."""
        return {
            'dummy': DummyClassifier(strategy='prior'),
            'logistic': LogisticRegression(max_iter=1000, class_weight='balanced',
                                           random_state=self.config.seed),
            'random_forest': RandomForestClassifier(
                n_estimators=self.cfg['random_forest_trees'], class_weight='balanced',
                random_state=self.config.seed, n_jobs=2, min_samples_leaf=5),
        }

    @staticmethod
    def _diem(variant: str, name: str, train: pd.DataFrame, test: pd.DataFrame,
              pred: np.ndarray, prob: np.ndarray) -> dict[str, Any]:
        """Một dòng bảng kết quả: cỡ mẫu, các chỉ số và ma trận nhầm lẫn."""
        y = test.target
        tn, fp, fn, tp = confusion_matrix(y, pred, labels=[0, 1]).ravel()
        return {'variant': variant, 'model': name, 'train_n': len(train), 'test_n': len(test),
                'accuracy': accuracy_score(y, pred),
                'precision': precision_score(y, pred, zero_division=0),
                'recall': recall_score(y, pred, zero_division=0),
                'f1': f1_score(y, pred, zero_division=0),
                'roc_auc': roc_auc_score(y, prob) if y.nunique() == 2 else np.nan,
                'tn': tn, 'fp': fp, 'fn': fn, 'tp': tp}

    def chay(self, df: pd.DataFrame, directory: str | Path) -> pd.DataFrame:
        """Chạy hai biến thể × ba mô hình trên cùng tập test, ghi hai CSV.

        Tham so:
            df: bảng bài đã ghép DOAJ (country_group, is_international, apc_status,
                num_countries, author_count, reference_count, citation_count).
            directory: thư mục ghi b_ket_qua_mo_hinh.csv và b_tam_quan_trong.csv.

        Tra ve:
            Bảng kết quả (6 dòng).
        """
        directory = Path(directory)
        train, test = self._chia_mau(df)
        scores, importance = [], []
        for variant in ['A', 'B']:
            categorical = COT_PHAN_LOAI + (['apc_status'] if variant == 'B' else [])
            prep = ColumnTransformer([
                ('numeric', Pipeline([('imputer', SimpleImputer(strategy='median')),
                                      ('scale', StandardScaler())]), COT_SO),
                ('categorical', OneHotEncoder(handle_unknown='ignore'), categorical)])
            cols = categorical + COT_SO
            for name, model in self._cac_mo_hinh().items():
                logger.info('mo-hinh %s: %s', variant, name)
                pipe = Pipeline([('prep', prep), ('model', model)])
                pipe.fit(train[cols], train.target)
                pred = pipe.predict(test[cols])
                prob = pipe.predict_proba(test[cols])[:, 1]
                scores.append(self._diem(variant, name, train, test, pred, prob))
                if name != 'dummy':
                    imp = permutation_importance(pipe, test[cols], test.target, n_repeats=3,
                                                 random_state=self.config.seed, scoring='f1')
                    importance.extend({'variant': variant, 'model': name, 'feature': c,
                                       'f1_decrease': v}
                                      for c, v in zip(cols, imp.importances_mean))
        result = pd.DataFrame(scores)
        result.to_csv(directory / 'b_ket_qua_mo_hinh.csv', index=False)
        pd.DataFrame(importance).to_csv(directory / 'b_tam_quan_trong.csv', index=False)
        return result
