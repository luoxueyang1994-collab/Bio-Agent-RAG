import pandas as pd
import os

# 50条黄金数据集 (25条 GMP Q7 + 25条 蛋白纯化手册)
data = [
    # --- ICH Q7 GMP Guidance (25 items) ---
    {"question": "Q7 指南适用的范围是什么？", "ground_truth": "该指南适用于药物（医药）产品制造中使用的活性药物成分（API）的制造。它涵盖了 API 的制造过程，但不涵盖最终药品的制备。", "source_file": "Q7-Good-Manufacturing-Practice-Guidance-for-Active-Pharmaceutical-Ingredients-Guidance-for-Industry.pdf", "category": "范围 (Scope)"},
    {"question": "根据 Q7，‘质量部门’(Quality Unit) 必须具备什么独立性？", "ground_truth": "质量部门必须独立于生产部门，这意味着质量人员的汇报路线不应受生产部门管理层的控制，以确保质量决策的客观性。", "source_file": "Q7-Good-Manufacturing-Practice-Guidance-for-Active-Pharmaceutical-Ingredients-Guidance-for-Industry.pdf", "category": "质量管理 (Quality Management)"},
    {"question": "API 生产中对人员的卫生健康有什么要求？", "ground_truth": "人员应保持良好的卫生习惯。患有传染病或体表有开放性伤口的人员不得从事直接接触 API、中间体或包装材料的工作，直到痊愈。", "source_file": "Q7-Good-Manufacturing-Practice-Guidance-for-Active-Pharmaceutical-Ingredients-Guidance-for-Industry.pdf", "category": "人员 (Personnel)"},
    {"question": "对于生产高致敏性物质（如青霉素）的厂房设施有什么特殊要求？", "ground_truth": "生产高致敏性物质（如青霉素或头孢菌素）应使用专用的生产区域，包括设施、空气处理系统和设备，以防止严重的交叉污染风险。", "source_file": "Q7-Good-Manufacturing-Practice-Guidance-for-Active-Pharmaceutical-Ingredients-Guidance-for-Industry.pdf", "category": "厂房与设施 (Buildings & Facilities)"},
    {"question": "工艺用水（Water）的质量标准应该如何确定？", "ground_truth": "工艺用水必须适合其预定用途。除非另有理由，否则用于 API 制造过程（如洗涤、结晶）的水至少应符合世界卫生组织 (WHO) 的饮用水质量指南。", "source_file": "Q7-Good-Manufacturing-Practice-Guidance-for-Active-Pharmaceutical-Ingredients-Guidance-for-Industry.pdf", "category": "水系统 (Water)"},
    {"question": "关键设备的清洁状态标识有什么要求？", "ground_truth": "主要设备应有明显的标识，以此以此表明其内容物和清洁状态（如：已清洁、待清洁、生产中）。", "source_file": "Q7-Good-Manufacturing-Practice-Guidance-for-Active-Pharmaceutical-Ingredients-Guidance-for-Industry.pdf", "category": "设备 (Equipment)"},
    {"question": "计算机化系统（Computerized Systems）在使用前需要做什么？", "ground_truth": "计算机化系统必须经过验证 (Validated)。验证的深度和范围取决于应用程序的多样性、复杂性和关键性。", "source_file": "Q7-Good-Manufacturing-Practice-Guidance-for-Active-Pharmaceutical-Ingredients-Guidance-for-Industry.pdf", "category": "计算机系统 (Computerized Systems)"},
    {"question": "原料（Raw Materials）接收时必须核对哪些信息？", "ground_truth": "接收时必须核对供应商标签上的名称、批号、数量，并检查包装是否破损或有篡改迹象。", "source_file": "Q7-Good-Manufacturing-Practice-Guidance-for-Active-Pharmaceutical-Ingredients-Guidance-for-Industry.pdf", "category": "物料管理 (Materials Management)"},
    {"question": "什么情况下可以对原料进行混批（Blending）？", "ground_truth": "混批是指将两个或多个批次的物料混合以生成均匀的批次。严禁将不合格的批次与合格批次混合以试图掩盖质量缺陷。只有符合规格的批次才能进行混批。", "source_file": "Q7-Good-Manufacturing-Practice-Guidance-for-Active-Pharmaceutical-Ingredients-Guidance-for-Industry.pdf", "category": "生产 (Production)"},
    {"question": "批生产记录（Batch Production Record）必须由谁审核？", "ground_truth": "所有批生产记录必须由质量部门（Quality Unit）审核和批准，以确定是否放行该批次。", "source_file": "Q7-Good-Manufacturing-Practice-Guidance-for-Active-Pharmaceutical-Ingredients-Guidance-for-Industry.pdf", "category": "文件 (Documentation)"},
    {"question": "偏差（Deviation）发生时应如何处理？", "ground_truth": "任何偏离既定程序的偏差都必须记录并解释。关键偏差必须进行调查，并确定根本原因和纠正措施。", "source_file": "Q7-Good-Manufacturing-Practice-Guidance-for-Active-Pharmaceutical-Ingredients-Guidance-for-Industry.pdf", "category": "生产 (Production)"},
    {"question": "什么是‘关键工艺参数’ (Critical Process Parameter, CPP)？", "ground_truth": "关键工艺参数是指如果不受控，会对产品的关键质量属性 (CQA) 产生影响的工艺参数（如温度、pH、时间等），必须在规定范围内监控。", "source_file": "Q7-Good-Manufacturing-Practice-Guidance-for-Active-Pharmaceutical-Ingredients-Guidance-for-Industry.pdf", "category": "定义 (Definition)"},
    {"question": "回顾性验证（Retrospective Validation）在什么情况下不再被推荐？", "ground_truth": "对于新工艺或发生了重大变更的工艺，不再推荐回顾性验证。回顾性验证仅适用于通过历史数据证明工艺处于受控状态且未发生重大变更的成熟工艺。", "source_file": "Q7-Good-Manufacturing-Practice-Guidance-for-Active-Pharmaceutical-Ingredients-Guidance-for-Industry.pdf", "category": "验证 (Validation)"},
    {"question": "清洁验证（Cleaning Validation）主要关注什么？", "ground_truth": "清洁验证应证实清洁程序能有效去除残留物（如API、洗涤剂）和微生物污染，使其达到预定的可接受限度。", "source_file": "Q7-Good-Manufacturing-Practice-Guidance-for-Active-Pharmaceutical-Ingredients-Guidance-for-Industry.pdf", "category": "验证 (Validation)"},
    {"question": "变更控制（Change Control）系统的目的是什么？", "ground_truth": "变更控制系统旨在评估所有可能影响生产、控制、设施、设备或产品质量的变更，确保变更是经过批准和验证的，不会对产品质量产生不利影响。", "source_file": "Q7-Good-Manufacturing-Practice-Guidance-for-Active-Pharmaceutical-Ingredients-Guidance-for-Industry.pdf", "category": "变更控制 (Change Control)"},
    {"question": "什么是‘返工’ (Reworking) 与 ‘再加工’ (Reprocessing) 的区别？", "ground_truth": "‘再加工’是重复既定的生产工艺步骤（如重结晶）。‘返工’是使用未包含在标准生产工艺中的不同步骤来处理不合格物料。返工需要更严格的验证和批准。", "source_file": "Q7-Good-Manufacturing-Practice-Guidance-for-Active-Pharmaceutical-Ingredients-Guidance-for-Industry.pdf", "category": "定义 (Definition)"},
    {"question": "对于退货（Returns）的 API，应如何处理？", "ground_truth": "退回的 API 必须被隔离标识。只有在确定其质量未受损（如容器密封完好、储存条件已知）后，才能考虑重新利用；否则应销毁或返工。", "source_file": "Q7-Good-Manufacturing-Practice-Guidance-for-Active-Pharmaceutical-Ingredients-Guidance-for-Industry.pdf", "category": "物料管理 (Materials Management)"},
    {"question": "客户投诉（Complaints）记录应保存多久？", "ground_truth": "投诉记录应在产品有效期后至少保存一年，或者是该批次分发后三年（以较长者为准）。", "source_file": "Q7-Good-Manufacturing-Practice-Guidance-for-Active-Pharmaceutical-Ingredients-Guidance-for-Industry.pdf", "category": "投诉 (Complaints)"},
    {"question": "合同制造商（Contract Manufacturer）的主要责任是什么？", "ground_truth": "合同制造商必须遵守 GMP，并允许委托方进行审计。具体的 GMP 责任应在质量协议（Quality Agreement）中详细规定。", "source_file": "Q7-Good-Manufacturing-Practice-Guidance-for-Active-Pharmaceutical-Ingredients-Guidance-for-Industry.pdf", "category": "合同生产 (Contract Manufacturing)"},
    {"question": "代理商、经纪人和贸易商（Agents, Brokers, Traders）如何管理文件？", "ground_truth": "他们必须建立可追溯系统，保存完整的记录，能够追踪 API 从生产商到客户的完整分销路径。", "source_file": "Q7-Good-Manufacturing-Practice-Guidance-for-Active-Pharmaceutical-Ingredients-Guidance-for-Industry.pdf", "category": "代理商 (Agents/Brokers)"},
    {"question": "在细胞培养/发酵工艺中，最重要的污染控制措施是什么？", "ground_truth": "在添加细胞基质、培养基和缓冲液时，必须采取封闭系统或层流保护，以防止微生物污染或病毒污染。病毒去除/灭活步骤是关键。", "source_file": "Q7-Good-Manufacturing-Practice-Guidance-for-Active-Pharmaceutical-Ingredients-Guidance-for-Industry.pdf", "category": "生物技术 (Biotech)"},
    {"question": "API 的有效期（Expiration Date）或复验期（Retest Date）应基于什么确立？", "ground_truth": "必须基于稳定性研究（Stability Studies）的数据来确定有效期或复验期。稳定性样品应模拟上市包装。", "source_file": "Q7-Good-Manufacturing-Practice-Guidance-for-Active-Pharmaceutical-Ingredients-Guidance-for-Industry.pdf", "category": "实验室控制 (Lab Control)"},
    {"question": "保留样品（Reserve Samples）的数量要求是什么？", "ground_truth": "保留样品的数量应足够进行至少两次全面的药典分析（不包括无菌和热原测试）。", "source_file": "Q7-Good-Manufacturing-Practice-Guidance-for-Active-Pharmaceutical-Ingredients-Guidance-for-Industry.pdf", "category": "实验室控制 (Lab Control)"},
    {"question": "如果分析结果出现 OOS，是否可以重新取样（Resampling）？", "ground_truth": "不应随意重新取样。只有在调查显示原始取样方法不当或样品不具有代表性时，才允许重新取样。", "source_file": "Q7-Good-Manufacturing-Practice-Guidance-for-Active-Pharmaceutical-Ingredients-Guidance-for-Industry.pdf", "category": "实验室控制 (Lab Control)"},
    {"question": "主生产指令（Master Production Instructions）必须包括哪些内容？", "ground_truth": "应包括：产品名称、工艺步骤详细说明、原料列表及用量、工艺参数范围、取样点、以及特殊的注意事项或安全说明。", "source_file": "Q7-Good-Manufacturing-Practice-Guidance-for-Active-Pharmaceutical-Ingredients-Guidance-for-Industry.pdf", "category": "文件 (Documentation)"},

    # --- Protein Purification Handbook (25 items) ---
    {"question": "CIPP 纯化策略代表哪三个阶段？", "ground_truth": "CIPP 代表 Capture（捕获）、Intermediate Purification（中间纯化）和 Polishing（精细纯化/抛光）。", "source_file": "1602015-Protein-Purification-Handbook.pdf", "category": "策略 (Strategy)"},
    {"question": "捕获阶段（Capture Phase）的主要目标是什么？", "ground_truth": "主要目标是快速从粗提物中分离、浓缩并稳定目标蛋白，去除主要有害杂质（如蛋白酶）。", "source_file": "1602015-Protein-Purification-Handbook.pdf", "category": "策略 (Strategy)"},
    {"question": "精细纯化阶段（Polishing Phase）主要目的是什么？", "ground_truth": "主要目的是去除微量的杂质（如聚合物、降解产物）和污染物，达到最终的结构要求，通常使用凝胶过滤（SEC）。", "source_file": "1602015-Protein-Purification-Handbook.pdf", "category": "策略 (Strategy)"},
    {"question": "亲和层析（Affinity Chromatography, AC）的最大优点是什么？", "ground_truth": "具有极高的选择性（Selectivity），通常能在一步操作中获得很高的纯度（有时 >95%）。", "source_file": "1602015-Protein-Purification-Handbook.pdf", "category": "技术原理 (Technique)"},
    {"question": "离子交换层析（IEX）的分离原理是什么？", "ground_truth": "基于蛋白质表面的净电荷差异。蛋白在特定 pH 下带电荷，与带相反电荷的层析树脂结合。", "source_file": "1602015-Protein-Purification-Handbook.pdf", "category": "技术原理 (Technique)"},
    {"question": "阴离子交换剂（Anion Exchanger）结合什么样的蛋白？", "ground_truth": "阴离子交换剂本身带正电荷，结合带负电荷（Anions）的蛋白质。", "source_file": "1602015-Protein-Purification-Handbook.pdf", "category": "技术原理 (Technique)"},
    {"question": "疏水层析（HIC）通常在什么条件下结合蛋白？", "ground_truth": "HIC 通常在高盐浓度下结合蛋白，因为高盐增强了疏水相互作用；随着盐浓度降低进行洗脱。", "source_file": "1602015-Protein-Purification-Handbook.pdf", "category": "技术原理 (Technique)"},
    {"question": "凝胶过滤层析（Gel Filtration / SEC）的分离依据是什么？", "ground_truth": "依据分子大小（流体动力学半径）。大分子无法进入珠子孔隙，先流出；小分子进入孔隙路径长，后流出。", "source_file": "1602015-Protein-Purification-Handbook.pdf", "category": "技术原理 (Technique)"},
    {"question": "IMAC 纯化中，咪唑（Imidazole）的作用是什么？", "ground_truth": "咪唑结构与组氨酸侧链相似，作为竞争剂。低浓度用于减少非特异性结合，高浓度用于将 His 标签蛋白从镍柱上洗脱下来。", "source_file": "1602015-Protein-Purification-Handbook.pdf", "category": "试剂 (Reagent)"},
    {"question": "在蛋白纯化前，样品必须经过什么处理？", "ground_truth": "必须进行澄清（Clarification），通常通过离心或过滤（0.45 µm 或 0.22 µm）去除颗粒物，防止堵塞层析柱。", "source_file": "1602015-Protein-Purification-Handbook.pdf", "category": "样品制备 (Sample Prep)"},
    {"question": "为什么在细胞裂解液中常加入 EDTA？", "ground_truth": "EDTA 是金属螯合剂，通过螯合金属离子来抑制金属蛋白酶的活性，保护目标蛋白不被降解。", "source_file": "1602015-Protein-Purification-Handbook.pdf", "category": "试剂 (Reagent)"},
    {"question": "但是，为什么在使用 Ni-NTA 柱时不能在样品中加入 EDTA？", "ground_truth": "因为 EDTA 会剥离 Ni-NTA 树脂上的镍离子，导致树脂失效，无法结合 His 标签蛋白。", "source_file": "1602015-Protein-Purification-Handbook.pdf", "category": "故障排查 (Troubleshooting)"},
    {"question": "GST 标签蛋白洗脱不下来的常见原因是什么？", "ground_truth": "可能是 GST 标签聚集或变性，或者洗脱缓冲液中的谷胱甘肽已氧化失效。应使用新鲜配制的还原型谷胱甘肽。", "source_file": "1602015-Protein-Purification-Handbook.pdf", "category": "故障排查 (Troubleshooting)"},
    {"question": "Protein A 和 Protein G 树脂主要用于纯化什么？", "ground_truth": "主要用于纯化抗体（IgG）。它们能特异性结合抗体的 Fc 区域。", "source_file": "1602015-Protein-Purification-Handbook.pdf", "category": "技术原理 (Technique)"},
    {"question": "什么叫‘穿透’ (Flow-through)？", "ground_truth": "指在上样过程中，不与层析柱结合、直接流出的组分。对于结合模式层析，杂质通常在穿透中；对于流穿模式，目标蛋白在穿透中。", "source_file": "1602015-Protein-Purification-Handbook.pdf", "category": "定义 (Definition)"},
    {"question": "层析柱的‘动态结合载量’ (Dynamic Binding Capacity, DBC) 受什么影响？", "ground_truth": "受流速、样品浓度、缓冲液条件以及树脂本身孔径和配基密度的影响。流速越快，DBC 通常越低。", "source_file": "1602015-Protein-Purification-Handbook.pdf", "category": "参数 (Parameter)"},
    {"question": "CIP (Cleaning In Place) 的目的是什么？", "ground_truth": "CIP 是在不拆卸层析柱的情况下，用化学试剂（如 NaOH）清洗树脂，去除沉淀的蛋白、脂质和色素，恢复柱效。", "source_file": "1602015-Protein-Purification-Handbook.pdf", "category": "维护 (Maintenance)"},
    {"question": "为什么有些蛋白纯化后会沉淀？", "ground_truth": "可能是因为蛋白浓度过高、pH 接近等电点 (pI)、盐浓度突变或温度变化导致疏水聚集。", "source_file": "1602015-Protein-Purification-Handbook.pdf", "category": "故障排查 (Troubleshooting)"},
    {"question": "脱盐（Desalting）通常使用什么层析柱？", "ground_truth": "通常使用凝胶过滤柱（如 Sephadex G-25），可以快速将缓冲液置换，去除小分子盐分。", "source_file": "1602015-Protein-Purification-Handbook.pdf", "category": "技术原理 (Technique)"},
    {"question": "如果层析柱背压（Back pressure）过高，可能是什么原因？", "ground_truth": "可能是柱头滤网堵塞、树脂压实过紧、缓冲液粘度过高或流速过快。", "source_file": "1602015-Protein-Purification-Handbook.pdf", "category": "故障排查 (Troubleshooting)"},
    {"question": "什么是‘等电点’ (pI)？", "ground_truth": "等电点是蛋白质净电荷为零时的 pH 值。在 pH > pI 时蛋白带负电，pH < pI 时带正电。", "source_file": "1602015-Protein-Purification-Handbook.pdf", "category": "定义 (Definition)"},
    {"question": "硫酸铵沉淀（Ammonium Sulfate Precipitation）的作用是什么？", "ground_truth": "利用高浓度盐“夺取”水分，使蛋白质疏水面暴露并聚集沉淀，常用于粗提阶段的体积浓缩和初步纯化。", "source_file": "1602015-Protein-Purification-Handbook.pdf", "category": "技术原理 (Technique)"},
    {"question": "His 标签通常由几个组氨酸组成？", "ground_truth": "最常见的是 6 个组氨酸 (6xHis)，也有 8xHis 或 10xHis。", "source_file": "1602015-Protein-Purification-Handbook.pdf", "category": "定义 (Definition)"},
    {"question": "如何去除 GST 标签？", "ground_truth": "通常在 GST 标签和目标蛋白之间设计特定的蛋白酶酶切位点（如 Thrombin, Factor Xa, PreScission Protease），纯化后用酶切除。", "source_file": "1602015-Protein-Purification-Handbook.pdf", "category": "实验操作 (Operation)"},
    {"question": "层析图谱中的‘分辨率’ (Resolution) 指的是什么？", "ground_truth": "指两个相邻色谱峰分离的程度。分辨率越高，两个峰分得越开，纯度越高。", "source_file": "1602015-Protein-Purification-Handbook.pdf", "category": "参数 (Parameter)"}
]

# 生成 CSV 文件
filename = "golden_dataset_rag_test_50.csv"
try:
    df.to_csv(filename, index=False, encoding='utf-8-sig')
    print(f"✅ 成功生成文件: {os.path.abspath(filename)}")
    print(f"共写入 {len(data)} 条测试数据。")
except ImportError:
    print("❌ 请先安装 pandas: pip install pandas")
except Exception as e:
    print(f"❌ 生成失败: {e}")