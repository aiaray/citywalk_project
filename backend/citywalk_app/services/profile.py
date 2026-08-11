import numpy as np
import pandas as pd

from citywalk_app.config import cluster_names
from citywalk_app.probability import sharp_gmm_probs, sharp_softmax


def build_profile_result(answers):
    # 处理 answers
    q2_selected = answers.get("q2", [])
    sub_scores = {}
    for val in q2_selected:
        sid = f"sub_{val}"
        sub_scores[val] = answers.get(sid, [])

    # 规则概率（子类打分） 
    if q2_selected:
        weights = {}
        for val in q2_selected:
            total = sum(sub_scores.get(val, [1]))
            weights[val] = total if total > 0 else 1
        total_w = sum(weights.values())
        probs = {c: (weights.get(cmap, 0) / total_w * 100 if total_w > 0 else 0) for cmap, c in {
            "nature": "自然休闲型",
            "history": "历史文化型",
            "art": "艺术潮流型",
            "food": "美食体验型",
            "social": "社交娱乐型"}.items()}
    else:
        # 如果没答子题，走模型预测
        df_dummy = pd.DataFrame(np.zeros((1, len(train_columns))), columns=train_columns)
        X_scaled = scaler.transform(df_dummy)
        k_probs = sharp_softmax(kmeans.transform(X_scaled))
        g_probs = sharp_gmm_probs(gmm.predict_proba(X_scaled))
        final_probs = [(k_probs[0, i] + g_probs[0, i]) / 2 for i in range(len(cluster_names))]
        total = sum(final_probs)
        probs = {cluster_names[i]: round(final_probs[i] / total * 100, 1) for i in range(len(cluster_names))}

    # 结果 
    final_category = max(probs, key=probs.get)
    result = {
        "success": True,
        "tags": {"primary": final_category,"all":[final_category]},
        "probs": probs
    }

    return result
