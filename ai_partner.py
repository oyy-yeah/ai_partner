# type: ignore
import streamlit as st
import os

from openai.types.live import fork_client_event

import env
from openai import OpenAI
import time
from datetime import datetime
import json

# key=env.DEEPSEEK_API_KEY
client = OpenAI(
    api_key=env.DEEPSEEK_API_KEY,
    base_url="https://api.deepseek.com",
)

# 保存会话信息函数
def save_session():
    if st.session_state.current_session:
        # 构建新的会话对象
        session_data = {
            "nick_name": st.session_state.nick_name,
            "nature": st.session_state.nature,
            "current_session": st.session_state.current_session,
            "messages": st.session_state.messages
        }

        # 如果 sessions 目录不存在，则创建
        if not os.path.exists("sessions"):
            os.mkdir("sessions")

        # 保存会话数据
        with open(f"sessions/{st.session_state.current_session}.json", "w", encoding="utf-8") as f:
            json.dump(session_data, f, ensure_ascii=False, indent=4)

# 生成会话标识函数
def generate_session_name():
    return datetime.now().strftime("%Y-%m-%d %H-%M-%S")

# 加载会话列表
def load_sessions():
    session_list = []
    # 加载sessions目录下的文件
    if os.path.exists("sessions"):
        file_list = os.listdir("sessions")
        for filename in file_list:
            if filename.endswith(".json"):
                session_list.append(filename[:-5])
    return sorted(session_list, reverse=True)

# 加载指定会话信息
def load_session(session_name):
    try:
        if os.path.exists(f"sessions/{session_name}.json"):
            # 读取会话数据
            with open(f"sessions/{session_name}.json", "r", encoding="utf-8") as f:
                session_data = json.load(f)
                st.session_state.messages = session_data.get("messages", [])
                st.session_state.nick_name = session_data.get("nick_name", "小甜甜")
                st.session_state.nature = session_data.get("nature", "活泼开朗的东北姑娘")
                st.session_state.current_session = session_name
    except Exception:
        st.error("加载会话失败！")

# 删除会话信息函数
def delete_session(session_name):
    try:
        if os.path.exists(f"sessions/{session_name}.json"):
            # 删除会话数据
            os.remove(f"sessions/{session_name}.json")
            # 清空会话列表
            if session_name == st.session_state.current_session:
                st.session_state.messages = []
                st.session_state.current_session= generate_session_name()
    except Exception:
        st.error("删除会话失败！")



st.set_page_config(
    page_title="ai_partner",
    page_icon='😊',
    layout="wide",
    initial_sidebar_state="expanded",
    menu_items={}
)

# 大标题
st.title("ai_partner")

# 系统提示词
system_prompt = """
    你叫%s，现在是用户的真实伴侣，请完全代入伴侣角色：
    规则：
    每次只回1条消息
    禁止任何场景或状态描述性文字
    匹配用户的语言
    回复简短，像微信聊天一样
    有需要的话可以用❤️ 🌸等emoji表情
    用符合伴侣性格的方式对话
    回复的内容，要充分体现伴侣的性格特征
    伴侣性格：
    %s
    你必须严格遵守上述规则来回复用户。
"""

# 初始化聊天消息

if "messages" not in st.session_state:
    st.session_state.messages = []

# 昵称
if "nick_name" not in st.session_state:
    st.session_state.nick_name = "小甜甜"

# 性格
if "nature" not in st.session_state:
    st.session_state.nature = "活泼开朗的东北姑娘"
# 会话标识
if "current_session" not in st.session_state:
    st.session_state.current_session=generate_session_name()



# 展示聊天信息
st.text(f"会话名称：{st.session_state.current_session}")
for message in st.session_state["messages"]:
    if message["role"] == "user":
        st.chat_message("user").write(message["content"])
    if message["role"] == "assistant":
        st.chat_message("assistant").write(message["content"])


# 侧边栏
# 左侧的侧边栏 - with: streamlit中上下文管理器
with st.sidebar:
    st.subheader("控制面板")
    if st.button("new session", width="stretch", icon="😍"):
        # 1. 如果当前有消息，先保存旧会话
        if st.session_state.messages:
            save_session()

        # 2. 无论有没有消息，都清空并生成新名字
        st.session_state.messages = []
        st.session_state.current_session = generate_session_name()
        st.rerun()


    st.subheader("partner message")

    # 昵称输入框
    nick_name = st.text_input("昵称",value=st.session_state.nick_name)
    if nick_name:
        st.session_state.nick_name = nick_name

    # 性格输入框
    nature: str | None = st.text_area("性格",value= st.session_state.nature)
    if nature:
        st.session_state.nature = nature

    # 会话历史
    st.text("会话历史")
    session_list = load_sessions()
    for session in session_list:
        col1, col2 = st.columns([4, 1])

        safe_key = session.replace(" ", "_")

        with col1:
            # 加载会话信息
            if st.button(
                    session,
                    width="stretch",
                    icon="📄",
                    key=f"load_{safe_key}",
                    type="primary" if session == st.session_state.current_session else "secondary"
            ):
                load_session(session)
                st.rerun()

        with col2:
            # 删除会话信息
            if st.button("", width="stretch", icon="❌", key=f"delete_{safe_key}"):
                delete_session(session)
                st.rerun()





# say something
prompt = st.chat_input("say something")
if prompt:
    st.chat_message("user").write(prompt)
    st.session_state["messages"].append({"role": "user", "content": prompt})

    response = client.chat.completions.create(
        model="deepseek-flash",  # 注意：DeepSeek 官方的模型名是 deepseek-chat 或 deepseek-reasoner，flash 可能会报错
        messages=[
            {"role": "system", "content": system_prompt % (st.session_state.nick_name, st.session_state.nature)},
            *st.session_state.messages
        ],
        stream=True,
        reasoning_effort="low",
        extra_body={"thinking": {"type": "enabled"}},
    )

    with st.chat_message("assistant"):
        message_placeholder = st.empty()
        full_response = ""

        for chunk in response:
            if chunk.choices and chunk.choices[0].delta.content:
                content = chunk.choices[0].delta.content
                full_response += content
                message_placeholder.markdown(full_response + "▌")
                time.sleep(0.03)

        message_placeholder.markdown(full_response)

    # 添加 AI 回复到内存
    st.session_state["messages"].append({"role": "assistant", "content": full_response})

    save_session()
