"""Dự báo hồi cứu: chia theo thời gian, không dùng trích dẫn làm biến đầu vào."""
import logging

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


class MoHinhDuBao:
    """Train A/B theo năm; preprocessing chỉ fit tập train."""
    def __init__(self, config):
        """Giữ cấu hình chia năm và seed để tái lập mô hình."""
        self.config = config

    def _chia_mau(self, df):
        """Tạo nhãn theo từng năm, rồi kiểm tra hai tập không trùng DOI."""
        d = df.dropna(subset=['citation_count', 'publication_year']).copy()
        d['target'] = (d.citation_count >= d.groupby('publication_year').citation_count.transform(
            lambda x: x.quantile(self.config.values['model']['top_quantile']))).astype(int)
        # Chuẩn hóa bool/NA một lần, dùng chung cho cả hai biến thể.
        for col in ['country_group', 'is_international', 'apc_status']:
            d[col] = d[col].astype('string').fillna('unknown').astype(object)
        train = d[d.publication_year.isin(self.config.values['model']['train_years'])]
        test = d[d.publication_year.isin(self.config.values['model']['test_years'])]
        if train.empty or test.empty or train.target.nunique() < 2:
            raise DuLieuRongError('Không đủ năm hoặc lớp cho huấn luyện và kiểm thử')
        if not d.doi.is_unique or train.doi.isin(test.doi).any():
            raise LoiDuAn('DOI trùng hoặc các năm train và test bị chồng lấn')
        return train, test

    def _mo_hinh(self):
        """Tạo các bộ phân loại mới cho từng biến thể."""
        return {
            'dummy': DummyClassifier(strategy='prior'),
            'logistic': LogisticRegression(max_iter=1000, class_weight='balanced',
                                           random_state=self.config.seed),
            'random_forest': RandomForestClassifier(
                n_estimators=self.config.values['model']['random_forest_trees'],
                class_weight='balanced', random_state=self.config.seed,
                n_jobs=2, min_samples_leaf=5),
        }

    def chay(self, df, directory):
        """So sánh hai biến thể trên cùng tập kiểm thử và lưu độ quan trọng đặc trưng."""
        train, test = self._chia_mau(df)
        scores, importance = [], []
        for variant in ['A', 'B']:
            categorical = ['country_group', 'is_international']
            if variant == 'B':
                categorical.append('apc_status')
            numeric = ['num_countries', 'author_count', 'reference_count']
            prep = ColumnTransformer([
                ('numeric', Pipeline([('imputer', SimpleImputer(strategy='median')),
                                      ('scale', StandardScaler())]), numeric),
                ('categorical', OneHotEncoder(handle_unknown='ignore'), categorical)])
            cols = categorical + numeric
            for name, model in self._mo_hinh().items():
                logging.info('Mô hình %s: %s', variant, name)
                pipe = Pipeline([('prep', prep), ('model', model)])
                pipe.fit(train[cols], train.target)
                pred = pipe.predict(test[cols])
                prob = pipe.predict_proba(test[cols])[:, 1]
                cm = confusion_matrix(test.target, pred, labels=[0, 1]).ravel()
                scores.append({'variant': variant, 'model': name,
                               'train_n': len(train), 'test_n': len(test),
                               'accuracy': accuracy_score(test.target, pred),
                               'precision': precision_score(test.target, pred, zero_division=0),
                               'recall': recall_score(test.target, pred, zero_division=0),
                               'f1': f1_score(test.target, pred, zero_division=0),
                               'roc_auc': (roc_auc_score(test.target, prob)
                                           if test.target.nunique() == 2 else np.nan),
                               'tn': cm[0], 'fp': cm[1], 'fn': cm[2], 'tp': cm[3]})
                if name != 'dummy':
                    imp = permutation_importance(pipe, test[cols], test.target, n_repeats=3,
                                                 random_state=self.config.seed, scoring='f1')
                    importance.extend({'variant': variant, 'model': name,
                                       'feature': c, 'f1_decrease': v}
                                      for c, v in zip(cols, imp.importances_mean))
        result = pd.DataFrame(scores)
        result.to_csv(directory / 'b_ket_qua_mo_hinh.csv', index=False)
        pd.DataFrame(importance).to_csv(directory / 'b_tam_quan_trong.csv', index=False)
        return result
