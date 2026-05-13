import json
import os
from pydantic import BaseModel, Field
from typing import List, Dict
from openai import OpenAI

# ==========================================
# 0. 配置大模型 API (请替换为你申请的 API_KEY 和 BASE_URL)
# ==========================================
client = OpenAI(
    api_key=os.getenv("OPENAI_API_KEY", "your-api-key-here"),
    base_url="https://api.openai.com/v1" # 如果用国内模型，替换为对应的兼容地址
)
MODEL_NAME = "gpt-4o" # 或你使用的具体模型名

# ==========================================
# 1. 定义 Agent 之间传递的数据结构 (Pydantic)
# ==========================================
class NetworkRequirement(BaseModel):
    departments: List[str] = Field(description="涉及的部门列表")
    security_rules: List[str] = Field(description="提取的安全与隔离规则")
    device_vendor: str = Field(description="目标设备厂商，如华为或思科")

class NetworkArchitecture(BaseModel):
    vlan_allocation: Dict[str, int] = Field(description="部门与VLAN ID的映射")
    subnet_allocation: Dict[str, str] = Field(description="部门与IP子网(CIDR)的映射")
    topology_tier: str = Field(description="建议的网络拓扑层级（如：二层架构或三层架构）")

# ==========================================
# 2. 定义具体的 Agent 实体
# ==========================================

def requirement_parsing_agent(user_input: str) -> str:
    """Agent 1: 需求解析 Agent - 负责将自然语言转化为结构化网络需求"""
    print("[\033[94mAgent 1 运行中\033[0m] 正在解析自然语言需求...")
    
    prompt = f"""
    你是一个资深网络架构师的助手。请从以下用户的自然语言描述中，提取出关键的网络构建需求。
    用户输入：{user_input}
    请以 JSON 格式输出，包含：departments(部门列表), security_rules(安全规则列表), device_vendor(设备厂商)。
    """
    
    response = client.chat.completions.create(
        model=MODEL_NAME,
        messages=[{"role": "user", "content": prompt}],
        response_format={"type": "json_object"}
    )
    return response.choices[0].message.content

def architecture_design_agent(parsed_requirements: str) -> str:
    """Agent 2: 架构设计 Agent - 负责VLAN划分和IP子网规划"""
    print("[\033[92mAgent 2 运行中\033[0m] 正在进行VLAN划分与IP子网计算（长链推理）...")
    
    prompt = f"""
    基于以下结构化需求，请设计网络基础架构：
    {parsed_requirements}
    
    你需要执行长链推理：
    1. 为每个部门分配唯一的 VLAN ID（10-100之间）。
    2. 为每个部门分配一个 /24 的私有 IP 子网（使用 192.168.x.0/24 规划）。
    3. 确定采用核心-接入两层架构还是核心-汇聚-接入三层架构。
    
    请严格以 JSON 格式输出，包含：vlan_allocation, subnet_allocation, topology_tier。
    """
    
    response = client.chat.completions.create(
        model=MODEL_NAME,
        messages=[{"role": "user", "content": prompt}],
        response_format={"type": "json_object"}
    )
    return response.choices[0].message.content

def config_generation_agent(architecture_plan: str, vendor: str, security_rules: list) -> str:
    """Agent 3: 配置生成 Agent - 负责输出最终的 CLI 刷机脚本"""
    print("[\033[93mAgent 3 运行中\033[0m] 正在生成核心交换机 CLI 刷机脚本...")
    
    prompt = f"""
    你是一个资深的 {vendor} 网络工程师。请基于以下架构设计和安全规则，生成核心交换机的初始化 CLI 配置脚本。
    
    架构设计：{architecture_plan}
    安全规则：{security_rules}
    
    要求：
    1. 包含 VLAN 创建。
    2. 包含 VLANIF/SVI 接口的 IP 配置（作为网关，通常取子网第一个可用 IP）。
    3. 如果有隔离需求，请生成对应的 ACL（访问控制列表）并应用。
    4. 仅输出配置代码块，不要解释。
    """
    
    response = client.chat.completions.create(
        model=MODEL_NAME,
        messages=[{"role": "user", "content": prompt}]
    )
    return response.choices[0].message.content

# ==========================================
# 3. 核心逻辑流 orchestrator
# ==========================================
def run_network_agent_workflow(user_request: str):
    print("="*50)
    print("🚀 启动企业级网络自动化 Agent 工作流")
    print("="*50)
    print(f"用户原始输入: {user_request}\n")
    
    # Step 1: 解析需求
    req_json_str = requirement_parsing_agent(user_request)
    req_data = json.loads(req_json_str)
    print(f"-> 解析结果: {json.dumps(req_data, ensure_ascii=False, indent=2)}\n")
    
    # Step 2: 架构设计
    arch_json_str = architecture_design_agent(req_json_str)
    arch_data = json.loads(arch_json_str)
    print(f"-> 架构方案: {json.dumps(arch_data, ensure_ascii=False, indent=2)}\n")
    
    # Step 3: 生成配置
    final_config = config_generation_agent(
        architecture_plan=arch_json_str, 
        vendor=req_data.get("device_vendor", "华为"),
        security_rules=req_data.get("security_rules", [])
    )
    
    print("="*50)
    print("✅ 最终生成的设备 CLI 配置:")
    print("="*50)
    print(final_config)

# ==========================================
# 4. 执行测试用例
# ==========================================
if __name__ == "__main__":
    # 模拟输入蓝剑公司的网络建设需求
    test_prompt = (
        "我们需要为蓝剑公司园区规划新的网络。公司目前主要包含两个部门：财务部和研发部。"
        "要求财务部和研发部的网络必须严格二层隔离，同时研发部需要能够访问外网的 8.8.8.8 DNS服务进行测试。"
        "请生成华为核心交换机的配置。"
    )
    
    run_network_agent_workflow(test_prompt)