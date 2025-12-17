# 文件名: bio_tools.py
from Bio.SeqUtils.ProtParam import ProteinAnalysis
import warnings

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
        # 定义常见的化学修饰风险基序 (Motifs)
        self.motifs = {
            "Deamidation (NG)": "NG",
            "Deamidation (NS)": "NS",
            "Isomerization (DG)": "DG",
            "Isomerization (DS)": "DS",
            "Oxidation (Met)": "M",
            # N-linked Glycosylation: N followed by anything but P, followed by S or T
            # Regex: N[^P][ST]
            "Glycosylation (N-X-S/T)": r"N[^P][ST]"
        }

    def scan_sequence(self, sequence: str):
        import re
        sequence = sequence.upper()
        risks = []

        for name, pattern in self.motifs.items():
            # 使用正则查找所有匹配的位置
            matches = [m.start() + 1 for m in re.finditer(pattern, sequence)]
            if matches:
                risks.append(f"⚠️ 发现 {name} 风险，位置: {matches}")
        
        if not risks:
            return "✅ 未发现明显的一级序列化学风险 (Clean Sequence)。"
        else:
            return "\n".join(risks)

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