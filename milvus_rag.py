import os
import sys
from dotenv import load_dotenv
from pymilvus import MilvusClient
from openai import OpenAI
from bio_tools import AntibodyAnalyzer
import re
# 在文件头部
from bio_tools import AntibodyAnalyzer, LiabilityScanner  # 👈 增加 LiabilityScanner
# 1. 核心：把当前目录加入系统路径，确保能找到 service 文件夹
sys.path.append(os.getcwd())

# 2. 加载环境变量 (用于获取 DASHSCOPE_API_KEY)
load_dotenv()

# ========================================================
# 🧬 策略注入：直接从 service 文件夹导入
# ========================================================
try:
    # 对应路径 service/core/rag/app/naive.py
    from service.core.rag.app.naive import chunk
    print("✅ 成功加载原始 DeepDoc 解析策略！")
except ImportError as e:
    print(f"❌ 加载策略失败: {e}")
    print("请确保 'service' 文件夹在当前目录下。")
    sys.exit(1)

# ========================================================
# 🚀 Milvus 引擎配置 (已修改为 Zilliz Cloud)
# ========================================================

# Zilliz Cloud 配置信息
URI = "your_zilliz_public_endpoint"
TOKEN = "your_zilliz_token"
COLLECTION_NAME = "antibody_sop"
DIMENSION = 1536  # text-embedding-v3-small

class MilvusProEngine:
    def __init__(self):
        print("🔗 正在连接 Zilliz Cloud 向量数据库...")
        # 初始化 Zilliz Cloud 客户端 (带 Token)
        self.client = MilvusClient(
            uri=URI,
            token=TOKEN 
        )
        print("✅ 数据库连接成功！")
        
        # 初始化 OpenAI/DashScope (用于 Embedding 和 LLM)
        self.llm_client = OpenAI(
            api_key=os.getenv("DASHSCOPE_API_KEY"),
            base_url=os.getenv("DASHSCOPE_BASE_URL")
        )
        
        # 创建集合 (如果不存在)
        if not self.client.has_collection(COLLECTION_NAME):
            print(f"📦 集合 {COLLECTION_NAME} 不存在，正在创建...")
            self.client.create_collection(
                collection_name=COLLECTION_NAME,
                dimension=DIMENSION,
                metric_type="COSINE",
                auto_id=True
            )
            print("✅ 集合创建完成")

    def _get_embedding(self, text: str):
        text = text.replace("\n", " ")
        # 注意：这里需要确保您的 .env 文件里配置了正确的 DashScope/OpenAI Key
        return self.llm_client.embeddings.create(
            input=[text], model="text-embedding-v2"
        ).data[0].embedding

    def _translate_query(self, query: str):
        try:
            res = self.llm_client.chat.completions.create(
                model="qwen2.5-72b-instruct",
                messages=[
                    {"role": "system", "content": "Translate to English keywords."},
                    {"role": "user", "content": query}
                ]
            )
            return res.choices[0].message.content.strip()
        except:
            return query

    # =====================================================
    # 📥 入库：调用 naive.chunk()
    # =====================================================
    def ingest(self, file_path):
        if not os.path.exists(file_path): return "❌ 文件不存在"
        print(f"🔄 调用 DeepDoc 解析 (naive.py): {os.path.basename(file_path)}...")

        try:
            # 这里的 chunk 就是 service/core/rag/app/naive.py 里的函数
            def dummy_callback(prog=None, msg=""): pass
            chunks_data = chunk(file_path, callback=dummy_callback)
            
        except Exception as e:
            return f"❌ 解析失败: {e}"

        if not chunks_data:
            return "⚠️ 解析结果为空"

        print(f"⚡ 解析成功，获得 {len(chunks_data)} 个片段，开始向量化并上传云端...")
        
        data_rows = []
        for item in chunks_data:
            # content_with_weight 是 DeepDoc 清洗后的高质量文本
            text = item.get("content_with_weight", "").strip()
            if not text: continue
            
            try:
                vec = self._get_embedding(text)
                
                data_rows.append({
                    "vector": vec,
                    "text": text,
                    "source": os.path.basename(file_path),
                    "doc_title": item.get("docnm_kwd", "")
                })
            except Exception as e:
                print(f"⚠️ 某条数据 Embedding 失败: {e}")
                continue

        # 批量插入 Zilliz Cloud
        if data_rows:
            self.client.insert(collection_name=COLLECTION_NAME, data=data_rows)
            return f"✅ 成功入库 {len(data_rows)} 条数据！(DeepDoc + Zilliz Cloud)"
        else:
            return "⚠️ 没有生成有效的数据行。"

    # =====================================================
    # 🔍 检索与回答
    # =====================================================
    # =====================================================
    # 🔍 检索与回答 (Debug 版)
    # =====================================================
    # =====================================================
    # 🔍 核心逻辑：检索 + 工具调用 + 回答 (Search & Ask)
    # =====================================================
    def ask(self, question):
        print(f"\n❓ 收到问题: {question}")
        
        # --- 🕵️‍♂️ 阶段1：意图识别与工具调用 (Bio-Agent) ---
        bio_context = ""
        # 正则匹配：查找长氨基酸序列 (连续10个以上大写字母)
        sequence_pattern = r'\b[ACDEFGHIKLMNPQRSTVWY]{10,}\b'
        match = re.search(sequence_pattern, question, re.IGNORECASE)
        
        if match:
            found_seq = match.group(0)
            print(f"🧬 [Bio-Agent] 检测到抗体序列: {found_seq[:10]}...")
            print(f"🔄 正在执行 Bio-Agent 全流程评估 (理化 + 排雷)...")
            
            try:
                # 1. 基础理化计算
                analyzer = AntibodyAnalyzer()
                phys_data = analyzer.analyze_physicochemical(found_seq)
                
                # 2. 🔥 新增：化学成药性扫雷
                scanner = LiabilityScanner()
                liability_report = scanner.scan_sequence(found_seq)
                
                # 3. 组装更专业的上下文
                bio_context = f"""
                【🔬 分子成药性综合评估报告 (由 Agent 实时计算)】
                
                [1] 基础理化性质 (Physicochemical Props):
                - 序列长度: {phys_data['sequence_length']} aa
                - 分子量 (MW): {phys_data['molecular_weight_Da']} Da
                - 等电点 (pI): {phys_data['pI']} (⚠️工艺提示: 避免在 pH {phys_data['pI']} 附近操作)
                - 亲疏水性 (GRAVY): {phys_data['gravy_score']} (负值亲水，正值疏水)
                - 稳定性指数: {phys_data['instability_index']} ({phys_data['is_stable_predicted']})

                [2] 风险扫描 (Liability Scan):
                {liability_report}
                """
                print("✅ 序列全维度分析完成！")
            except Exception as e:
                print(f"⚠️ 工具调用出错: {e}")

        # --- 🕵️‍♂️ 阶段2：RAG 语义检索 (修复变量定义问题) ---
        print("🔍 正在数据库中检索相关文档...")
        
        # 1. 翻译问题
        queries = [question]
        try:
            en_query = self._translate_query(question)
            if en_query and en_query != question:
                queries.append(en_query)
        except:
            pass

        # 2. 向量搜索
        search_res = []
        for q in queries:
            try:
                res = self.client.search(
                    collection_name=COLLECTION_NAME,
                    data=[self._get_embedding(q)],
                    limit=3,
                    output_fields=["text", "source"]
                )
                if res: search_res.extend(res[0])
            except: pass

        # 3. 构建 RAG 上下文 (这里定义 rag_context)
        rag_context = ""
        seen = set()
        for i, hit in enumerate(search_res):
            txt = hit['entity']['text']
            src = hit['entity']['source']
            if txt not in seen:
                seen.add(txt)
                rag_context += f"##文献片段 {i+1}## (来源: {src})\n{txt}\n\n"

        # --- 🕵️‍♂️ 阶段3：生成最终回答 ---
        
        # 如果既没搜到文档，也没算到数据，那就没办法了
        if not rag_context and not bio_context:
            return "❌ 知识库中未找到相关内容，且未检测到有效序列。"

        print("🤖 正在调用大模型生成综合报告...")
        
        # 这里的 prompt 逻辑同时利用了 bio_context 和 rag_context
        prompt = f"""
你是一个资深的抗体分子设计专家 (Senior Antibody Engineer)。请基于【成药性评估数据】和【参考知识库】对该分子进行 Go/No-Go 决策。

### 🧬 成药性评估数据 (实时计算)
{bio_context if bio_context else "无序列数据"}

### 📚 参考知识库 (RAG检索)
{rag_context if rag_context else "无相关文献"}

### 用户问题
{question}

### 💡 专家回复逻辑 (Workflow):
1. **风险一票否决 (Red Flag)**: 首先检查 [风险扫描] 部分。如果发现 **N-linked Glycosylation (糖基化)** 或 **NG Deamidation (脱酰胺)**，必须发出红色警报，并建议突变（如 N->Q）。
   

[Image of N-linked glycosylation site structure]

2. **工艺适应性**: 根据 pI 和疏水性，评估下游纯化难度。
3. **最终建议**:
   - 🟢 **Green Light**: 风险低，建议推进。
   - 🔴 **Red Light**: 存在高风险，建议分子优化。

请保持专业、客观，并在建议中引用相关的纯化或制剂策略。
"""

        try:
            res = self.llm_client.chat.completions.create(
                model="qwen-plus", 
                messages=[{"role": "user", "content": prompt}]
            )
            return res.choices[0].message.content
        except Exception as e:
            return f"❌ 大模型生成失败: {e}"
# ==========================================
# 👇 请确保文件末尾包含以下启动代码
# ==========================================

# 1. 实例化引擎（这一步会打印 "🔗 正在连接..."）
rag_engine = MilvusProEngine()

# 2. 命令行入口
if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--ingest", help="文件路径")
    parser.add_argument("--query", help="查询问题")
    args = parser.parse_args()

    # 3. 根据命令执行操作
    if args.ingest:
        print(rag_engine.ingest(args.ingest))
    elif args.query:
        print(rag_engine.ask(args.query))