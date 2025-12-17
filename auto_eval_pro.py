import pandas as pd
import time
import re
import numpy as np
from tqdm import tqdm
from milvus_rag import MilvusProEngine, COLLECTION_NAME

# ================= 配置区域 =================
INPUT_CSV = "golden_dataset_rag_test_50.csv"
OUTPUT_CSV = "evaluation_report_pro.csv"
K_VALUES = [1, 3, 5]  # 评估 Recall@1, Recall@3, Recall@5
# ===========================================

def calculate_retrieval_metrics(engine, question, target_source):
    """
    计算检索层的核心指标: Hit@K, Rank
    """
    # 获取问题的向量
    query_vec = engine._get_embedding(question)
    
    # 搜索 Top-10 (为了计算 Recall@5 和 MRR，我们需要搜多一点)
    try:
        res = engine.client.search(
            collection_name=COLLECTION_NAME,
            data=[query_vec],
            limit=10,
            output_fields=["source", "text"]
        )
        hits = res[0]
    except Exception as e:
        print(f"检索失败: {e}")
        return {k: 0 for k in K_VALUES}, 0

    # 提取搜索到的文件名列表
    retrieved_sources = [hit['entity']['source'] for hit in hits]
    
    # 计算 Metrics
    metrics = {}
    
    # 1. Recall@K
    for k in K_VALUES:
        # 只要前 K 个里包含目标文件，就算命中
        # 注意：这里做的是宽松匹配，只要文件名包含即可 (防止路径差异)
        is_hit = any(target_source in src for src in retrieved_sources[:k])
        metrics[f"Recall@{k}"] = 1 if is_hit else 0
    
    # 2. MRR (Mean Reciprocal Rank)
    # 找到目标文件第一次出现的位置 (Rank, 从1开始)
    rank = 0
    for i, src in enumerate(retrieved_sources):
        if target_source in src:
            rank = i + 1
            break
    
    mrr = 1.0 / rank if rank > 0 else 0.0
    
    return metrics, mrr, retrieved_sources

def llm_judge_score(llm_client, question, ground_truth, model_answer, retrieved_contexts):
    """
    LLM 裁判员：评估回答质量 (Fidelity & Relevance)
    """
    if not model_answer or "未找到" in model_answer or "无法回答" in model_answer:
        return 0, "无有效回答 (拒答)"

    # 构造更严格的 Prompt
    prompt = f"""
    你是一个生物制药领域的专家评审。请评估【AI 回答】的质量。
    
    【问题】：{question}
    【标准答案】：{ground_truth}
    【AI 回答】：{model_answer}
    【检索到的上下文摘要】：{str(retrieved_contexts)[:500]}...
    
    请打分 (0-10) 并简述理由。
    评分标准：
    - 10分：完全准确，逻辑清晰，且正确引用了上下文信息。
    - 8-9分：核心正确，细节稍有缺失。
    - 5-7分：部分正确，但包含未经验证的废话。
    - 1-4分：存在事实性错误或严重幻觉。
    - 0分：完全错误或答非所问。
    
    返回格式：分数|理由
    例如：9|回答准确，且补充了正确的缓冲液建议。
    """
    try:
        res = llm_client.chat.completions.create(
            model="qwen-plus",
            messages=[{"role": "user", "content": prompt}]
        )
        content = res.choices[0].message.content.strip()
        
        if "|" in content:
            score_str, reason = content.split("|", 1)
        else:
            # 尝试提取数字
            match = re.search(r'\d+', content)
            score_str = match.group() if match else "0"
            reason = content
            
        return int(score_str), reason
    except:
        return 0, "评分过程出错"

def main():
    print("🚀 正在初始化 RAG 引擎 (Pro版)...")
    engine = MilvusProEngine()
    
    print(f"📂 加载黄金数据集: {INPUT_CSV}")
    try:
        df = pd.read_csv(INPUT_CSV)
    except FileNotFoundError:
        print("❌ 文件未找到！")
        return

    results = []
    print(f"⚡ 开始对 {len(df)} 个样本进行全方位评估...")
    
    # 统计器
    total_mrr = 0
    total_latency = 0
    
    for idx, row in tqdm(df.iterrows(), total=len(df)):
        q = row['question']
        gt = row['ground_truth']
        target_src = row['source_file']
        
        t0 = time.time()
        
        # --- 1. 检索层评估 ---
        retrieval_metrics, mrr, retrieved_docs = calculate_retrieval_metrics(engine, q, target_src)
        total_mrr += mrr
        
        # --- 2. 生成层评估 ---
        # 实际调用 RAG 生成
        rag_ans = engine.ask(q)
        t1 = time.time()
        latency = t1 - t0
        total_latency += latency
        
        # --- 3. 质量层评估 ---
        quality_score, reason = llm_judge_score(engine.llm_client, q, gt, rag_ans, retrieved_docs)
        
        # 记录单条结果
        record = {
            "id": idx,
            "question": q,
            "target_source": target_src,
            "mrr_score": round(mrr, 4),
            "quality_score": quality_score,
            "latency": round(latency, 2),
            "judge_reason": reason,
            "rag_answer_snippet": rag_ans[:100] + "..."
        }
        # 合并 Recall 指标
        record.update(retrieval_metrics)
        results.append(record)

    # ================= 📊 生成最终分析报告 =================
    res_df = pd.DataFrame(results)
    
    print("\n" + "="*50)
    print("🧪 Bio-Agent RAG 系统量化评测报告")
    print("="*50)
    
    print(f"\n1️⃣ 检索性能 (Retrieval Performance):")
    print(f"   - MRR (平均倒数排名): {total_mrr / len(df):.4f} (越接近1越好)")
    for k in K_VALUES:
        recall_k = res_df[f"Recall@{k}"].mean() * 100
        print(f"   - Recall@{k}: {recall_k:.2f}% (前{k}个结果命中率)")
        
    print(f"\n2️⃣ 生成质量 (Generation Quality):")
    print(f"   - 平均质量分 (LLM Judge): {res_df['quality_score'].mean():.2f} / 10.0")
    print(f"   - 完美回答率 (Score>=9): {(len(res_df[res_df['quality_score']>=9]) / len(df) * 100):.1f}%")
    print(f"   - 错误/幻觉率 (Score<=4): {(len(res_df[res_df['quality_score']<=4]) / len(df) * 100):.1f}%")
    
    print(f"\n3️⃣ 系统性能 (System Latency):")
    print(f"   - 平均响应时间: {total_latency / len(df):.2f} 秒/条")
    
    print("="*50)
    
    res_df.to_csv(OUTPUT_CSV, index=False, encoding='utf-8-sig')
    print(f"✅ 原始数据已保存至: {OUTPUT_CSV}")
    print("💡 建议：如果 Recall@3 低于 80%，请检查 Embedding 模型或切分策略。")
    print("💡 建议：如果 MRR 很低，尝试引入 Re-ranker (重排序) 模块。")

if __name__ == "__main__":
    main()