# 文件名: bio_tools.py
from Bio.SeqUtils.ProtParam import ProteinAnalysis
import warnings
import re
# 忽略 BioPython 的一些版本警告
warnings.filterwarnings("ignore")

class AntibodyAnalyzer:
    def __init__(self):
        pass

    def analyze_physicochemical(self, sequence: str):
        """
        工具 1：基础理化性质分析
        输入：氨基酸序列
        输出：字典（包含分子量、等电点、不稳定系数等）
        """
        # 预处理：去除空格和换行
        clean_seq = sequence.replace(" ", "").replace("\n", "").upper()
        
        analysed_seq = ProteinAnalysis(clean_seq)
        
        # 1. 计算分子量 (Molecular Weight)
        mw = analysed_seq.molecular_weight()
        
        # 2. 计算等电点 (Isoelectric Point, pI)
        pi = analysed_seq.isoelectric_point()
        
        # 3. 计算亲疏水性总平均值 (GRAVY)
        # 正值表示疏水，负值表示亲水
        gravy = analysed_seq.gravy()
        
        # 4. 估算消光系数 (Extinction Coefficient)
        # 用于通过 UV280 测定浓度
        epsilon = analysed_seq.molar_extinction_coefficient()
        
        # 5. 不稳定性指数 (Instability Index)
        # < 40 认为是稳定的，> 40 认为是不稳定的
        instability = analysed_seq.instability_index()

        result = {
            "sequence_length": len(clean_seq),
            "molecular_weight_Da": round(mw, 2),
            "pI": round(pi, 2),
            "gravy_score": round(gravy, 3),
            "instability_index": round(instability, 2),
            "is_stable_predicted": "Stable" if instability < 40 else "Unstable",
            "extinction_coefficient": epsilon
        }
        return result

# bio_tools.py (追加代码)

class LiabilityScanner:
    def __init__(self):
        # 定义高风险基序 (Motifs)
        # 键是风险名称，值是正则表达式
        self.motifs = {
            "N-linked Glycosylation (糖基化)": r"N[^P][ST]",  # N-X-S/T (X不能是P)
            "Deamidation (NG - 脱酰胺)": r"NG",              # 极高风险
            "Deamidation (NS - 脱酰胺)": r"NS",              # 中等风险
            "Isomerization (DG - 异构化)": r"DG",            # 酸性条件下易发生
            "Isomerization (DS - 异构化)": r"DS",
            "Cleavage (DP - 酸水解)": r"DP",                 # Asp-Pro 键在酸性下易断裂
            "Oxidation (Met - 氧化)": r"M",                  # 甲硫氨酸易被氧化
            "Unpaired Cys (游离半胱氨酸)": r"C(?![^C]*$)"     # 简单的检测，实际需结构判断
        }

    def scan_sequence(self, sequence: str):
        """扫描序列并返回风险报告"""
        sequence = sequence.upper().replace("\n", "").replace(" ", "")
        risks = []
        
        # 遍历所有风险模式
        for name, pattern in self.motifs.items():
            matches = [m.start() + 1 for m in re.finditer(pattern, sequence)]
            if matches:
                # 区分风险等级
                level = "🔴 [高危]" if "Glycosylation" in name or "NG" in name else "⚠️ [警告]"
                if "Oxidation" in name: level = "ℹ️ [提示]" # 氧化通常可以通过工艺控制
                
                risks.append(f"{level} {name}: 位置 {matches}")

        if not risks:
            return "✅ 该序列很干净，未发现明显的一级序列化学风险 (Clean Sequence)。"
        else:
            header = "💣 发现以下成药性风险 (Liabilities):"
            return header + "\n" + "\n".join(risks)

# --- 测试代码 ---
if __name__ == "__main__":
    # 这是一个典型的 Herceptin (Trastuzumab) 重链可变区序列示例
    test_seq = """
    EVQLVESGGGLVQPGGSLRLSCAASGFNIKDTYIHWVRQAPGKGLEWVARIYPTNGYTRY
    ADSVKGRFTISADTSKNTAYLQMNSLRAEDTAVYYCSRWGGDGFYAMDYWGQGTLVTVSS
    """
    
    tool = AntibodyAnalyzer()
    report = tool.analyze_physicochemical(test_seq)
    
    print("🧪 分析报告:")
    for k, v in report.items():
        print(f"{k}: {v}")