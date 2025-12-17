import xxhash
import datetime
import os
import json
from typing import List, Dict, Any
import numpy as np

# ==============================================================================
# 🟢 还原：保持您原汁原味的导入，不做任何 try-catch 修改
# ==============================================================================
from service.core.rag.app.naive import chunk
from service.core.rag.utils.es_conn import ESConnection
from service.core.rag.nlp.model import generate_embedding

def dummy(prog=None, msg=""):
    pass

def parse(file_path):
    # 使用自定义的 PDF 解析器
    result = chunk(file_path, callback=dummy)
    return result

def batch_generate_embeddings(texts: List[str], batch_size: int = 10) -> List[List[float]]:
    """
    批量生成文本的向量嵌入
    """
    try:
        # 直接使用批量处理功能
        embeddings = generate_embedding(texts)
        return embeddings if embeddings is not None else []
    except Exception as e:
        print(f"批量生成向量失败: {e}")
        return []

# 🟢【修改点 1】增加 tag 参数，默认为 "general"
def process_items(items: List[Dict[str, Any]], file_name: str, index_name: str, tag: str = "general") -> List[Dict[str, Any]]:
    """
    批量处理数据项
    """
    try:
        # 准备批量处理的数据
        texts = [item["content_with_weight"] for item in items]
        # 批量生成向量
        embeddings = batch_generate_embeddings(texts)
        
        # 处理每个数据项
        results = []
        for item, embedding in zip(items, embeddings):
            # 生成 chunk_id
            chunck_id = xxhash.xxh64((item["content_with_weight"] + index_name).encode("utf-8")).hexdigest()

            # 构建数据字典
            d = {
                "id": chunck_id,
                "content_ltks": item["content_ltks"],
                "content_with_weight": item["content_with_weight"],
                "content_sm_ltks": item["content_sm_ltks"],
                "important_kwd": [],
                "important_tks": [],
                "question_kwd": [],
                "question_tks": [],
                "create_time": str(datetime.datetime.now()).replace("T", " ")[:19],
                "create_timestamp_flt": datetime.datetime.now().timestamp(),
                
                # 🟢【关键修改】在这里把 tag 塞进去！
                "tag": tag 
            }

            d["kb_id"] = index_name
            d["docnm_kwd"] = item["docnm_kwd"]
            d["title_tks"] = item["title_tks"]
            d["doc_id"] = xxhash.xxh64(file_name.encode("utf-8")).hexdigest()
            d["docnm"] = file_name
            
            # 将嵌入向量存储到字典中
            d[f"q_{len(embedding)}_vec"] = embedding

            results.append(d)

        return results

    except Exception as e:
        print(f"process_items error: {e}")
        return []

# 🟢【修改点 2】增加 tag 参数，并透传给 process_items
def execute_insert_process(file_path: str, file_name: str, index_name: str, tag: str = "general"):
    """
    执行文档处理和插入 Elasticsearch 的函数
    """
    # 解析文档
    print(f"📄 开始解析文件: {file_name} ...")
    documents = parse(file_path)
    if not documents:
        print(f"No documents found in {file_path}")
        return

    # 批量处理文档
    # 🟢【关键修改】调用 process_items 时传入 tag
    processed_documents = process_items(documents, file_name, index_name, tag=tag)
    
    if not processed_documents:
        print(f"Failed to process documents from {file_path}")
        return

    # 批量插入 ES
    try:
        es_connection = ESConnection()
        es_connection.insert(documents=processed_documents, indexName=index_name)
        print(f"Successfully inserted {len(processed_documents)} documents into ES [Tag: {tag}]")
    except Exception as e:
        print(f"Failed to insert documents into ES: {e}")

# ==============================================================================
# 🟢【修改点 3】主程序逻辑调整：支持多文件处理
# ==============================================================================
if __name__ == "__main__":
    
    # 基础路径配置
    base_dir = "/mnt/d/wsl/project/gsk-poc/storage/file/"
    output_dir = "/mnt/d/wsl/project/gsk-poc/storage/output/"
    
    # 建议使用统一的索引名称，数据通过 tag 区分
    index_name = "knowledge_base_v1" 

    # 待处理的任务清单
    tasks = [
        {
            "filename": "Q7-Good-Manufacturing-Practice-Guidance-for-Active-Pharmaceutical-Ingredients-Guidance-for-Industry.pdf",
            "tag": "compliance"  # 🟢 法规文件
        },
        {
            "filename": "GE_Strategies for protein purification_1-60",
            "tag": "technical"   # 🟢 技术手册
        },
        {
            "filename": "GE_Strategies for protein purification_61-120",
            "tag": "technical"   # 🟢 技术手册
        },
        {
            "filename": "GE_Strategies for protein purification_121-167",
            "tag": "technical"   # 🟢 技术手册
        },
    ]

    for task in tasks:
        file_name = task["filename"]
        tag = task["tag"]
        file_path = os.path.join(base_dir, file_name)
        
        # 动态生成每个文件的缓存 json 路径，避免文件名冲突
        output_file = os.path.join(output_dir, f"{file_name}.json")

        print(f"\n🚀 开始处理任务: {file_name} [Tag: {tag}]")

        # 检查源文件是否存在
        if not os.path.exists(file_path):
            print(f"⚠️ 文件不存在，跳过: {file_path}")
            continue

        # 1. 解析与处理（带缓存逻辑）
        if not os.path.exists(output_file):
            documents = parse(file_path)
            
            # 🟢 传入 tag
            result = process_items(documents, file_name, index_name, tag=tag)

            # 将结果保存到本地文件
            os.makedirs(os.path.dirname(output_file), exist_ok=True)
            with open(output_file, "w", encoding="utf-8") as f:
                json.dump(result, f, ensure_ascii=False, indent=4)
            print(f"结果已保存到本地文件: {output_file}")
        else:
            # 如果本地文件存在，则从文件中读取结果
            with open(output_file, "r", encoding="utf-8") as f:
                result = json.load(f)
            print(f"从本地文件加载结果: {output_file}")

        # 2. 插入 ES
        try:
            es_connection = ESConnection()
            es_connection.insert(documents=result, indexName=index_name)
            print(f"✅ ES 入库成功: {file_name}")
        except Exception as e:
            print(f"❌ ES 入库失败: {e}")