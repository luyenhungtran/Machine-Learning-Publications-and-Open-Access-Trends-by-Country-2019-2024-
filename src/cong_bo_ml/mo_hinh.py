"""Dự báo hồi cứu: chia theo thời gian, không dùng trích dẫn làm biến đầu vào."""
from __future__ import annotations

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
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from .lop_co_so import DuLieuRongError, LoiDuAn

logger = logging.getLogger(__name__)


class MoHinhDuBao:
    """Train A/B theo năm; preprocessing chỉ fit tập train."""

    def __init__(self, config: Any) -> None:
        self.config = config

    def chay(self, df: pd.DataFrame, directory: Path) -> pd.DataFrame:
        """Huấn luyện và đánh giá các mô hình hồi cứu trên tập train/test theo năm.

        Tham so:
            df: bảng bài báo đã làm sạch và ghép DOAJ.
            directory: thư mục ghi bảng kết quả và tầm quan trọng biến.

        Tra ve:
            Bảng điểm đánh giá cho từng biến thể và mô hình.

        Ngoai le:
            DuLieuRongError: khi không đủ dữ liệu hoặc lớp để huấn luyện/kiểm thử.
            LoiDuAn: khi DOI bị trùng hoặc năm train/test chồng lấn.
        """
        d = df.dropna(subset=['citation_count', 'publication_year']).copy()
        d['target'] = (
            d.citation_count
            >= d.groupby('publication_year').citation_count.transform(
                lambda x: x.quantile(self.config.values['model']['top_quantile'])
            )
        ).astype(int)
        # Chuẩn hóa bool/NA một lần, dùng chung cho cả hai biến thể.
        for col in ['country_group', 'is_international', 'apc_status']:
            d[col] = d[col].astype('string').fillna('unknown').astype(object)
        train = d[d.publication_year.isin(self.config.values['model']['train_years'])]
        test = d[d.publication_year.isin(self.config.values['model']['test_years'])]
        if train.empty or test.empty or train.target.nunique() < 2:
            raise DuLieuRongError('Không đủ năm hoặc lớp cho huấn luyện và kiểm thử')
        if not d.doi.is_unique or train.doi.isin(test.doi).any():
            raise LoiDuAn('DOI trùng hoặc các năm train và test bị chồng lấn')
        scores, importance = [], []
        n_trees = self.config.values['model']['random_forest_trees']
        for variant in ['A', 'B']:
            categorical = ['country_group', 'is_international'] + (
                ['apc_status'] if variant == 'B' else []
            )
            numeric = ['num_countries', 'author_count', 'reference_count']
            prep = ColumnTransformer([
                ('numeric', Pipeline([
                    ('imputer', SimpleImputer(strategy='median')),
                    ('scale', StandardScaler()),
                ]), numeric),
                ('categorical', OneHotEncoder(handle_unknown='ignore'), categorical),
            ])
            models = {
                'dummy': DummyClassifier(strategy='prior'),
                'logistic': LogisticRegression(
                    max_iter=1000, class_weight='balanced', random_state=self.config.seed,
                ),
                'random_forest': RandomForestClassifier(
                    n_estimators=n_trees, class_weight='balanced',
                    random_state=self.config.seed, n_jobs=2, min_samples_leaf=5,
                ),
            }
            cols = categorical + numeric
            for name, model in models.items():
                logger.info('Mô hình %s: %s', variant, name)
                pipe = Pipeline([('prep', prep), ('model', model)])
                pipe.fit(train[cols], train.target)
                pred = pipe.predict(test[cols])
                prob = pipe.predict_proba(test[cols])[:, 1]
                cm = confusion_matrix(test.target, pred, labels=[0, 1]).ravel()
                auc = roc_auc_score(test.target, prob) if test.target.nunique() == 2 else np.nan
                scores.append({
                    'variant': variant, 'model': name,
                    'train_n': len(train), 'test_n': len(test),
                    'accuracy': accuracy_score(test.target, pred),
                    'precision': precision_score(test.target, pred, zero_division=0),
                    'recall': recall_score(test.target, pred, zero_division=0),
                    'f1': f1_score(test.target, pred, zero_division=0),
                    'roc_auc': auc,
                    'tn': cm[0], 'fp': cm[1], 'fn': cm[2], 'tp': cm[3],
                })
                if name != 'dummy':
                    imp = permutation_importance(
                        pipe, test[cols], test.target, n_repeats=3,
                        random_state=self.config.seed, scoring='f1',
                    )
                    importance.extend(
                        {'variant': variant, 'model': name, 'feature': c, 'f1_decrease': v}
                        for c, v in zip(cols, imp.importances_mean)
                    )
        result = pd.DataFrame(scores)
        result.to_csv(directory / 'b_ket_qua_mo_hinh.csv', index=False)
        pd.DataFrame(importance).to_csv(directory / 'b_tam_quan_trong.csv', index=False)
        return result
