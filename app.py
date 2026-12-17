from abc import ABC, abstractmethod
from dataclasses import dataclass
import math
import textwrap
from typing import Generic, List, TypeVar

TInput = TypeVar("TInput")


# ==========================================
# 1. Domain Models & Repository (資料與核心邏輯層)
# ==========================================
@dataclass(frozen=True)
class Mushroom:
    category: str
    name: str
    hp: int

    def __post_init__(self) -> None:
        if self.hp <= 0:
            raise ValueError("蘑菇血量必須大於 0")

    def display_label(self) -> str:
        return f"{self.name} (血量: {self.hp:,})"


@dataclass(frozen=True)
class PowerInput:
    power: int


@dataclass(frozen=True)
class DurationInput:
    hours: int
    minutes: int

    @property
    def total_minutes(self) -> int:
        return self.hours * 60 + self.minutes


class MushroomRepository:
    def __init__(self) -> None:
        self._mushrooms: tuple[Mushroom, ...] = (
            Mushroom("一般普通", "白 / 粉 / 冰藍", 621000),
            Mushroom("一般普通", "黃 / 藍", 645800),
            Mushroom("一般普通", "紅", 670600),
            Mushroom("一般普通", "灰", 695500),
            Mushroom("一般普通", "紫", 720300),
            Mushroom("大型普通", "白 / 粉 / 冰藍", 2700000),
            Mushroom("大型普通", "黃 / 藍", 2808000),
            Mushroom("大型普通", "紅", 2916000),
            Mushroom("大型普通", "灰", 3024000),
            Mushroom("大型普通", "紫", 3132000),
            Mushroom("一般元素", "毒", 3783200),
            Mushroom("一般元素", "水 / 電", 3816700),
            Mushroom("一般元素", "火", 3850200),
            Mushroom("一般元素", "水晶", 3883600),
            Mushroom("大型元素", "毒", 13424400),
            Mushroom("大型元素", "水 / 電", 13543200),
            Mushroom("大型元素", "火", 13662000),
            Mushroom("大型元素", "水晶", 13780800),
            Mushroom("活動", "一般活動蘑菇", 648000),
            Mushroom("活動", "特殊活動變體", 676000),
            Mushroom("活動", "巨大活動蘑菇", 3456000),
        )

    def get_categories(self) -> List[str]:
        seen: List[str] = []
        for mushroom in self._mushrooms:
            if mushroom.category not in seen:
                seen.append(mushroom.category)
        return seen

    def get_by_category(self, category: str) -> List[Mushroom]:
        return [m for m in self._mushrooms if m.category == category]


# ==========================================
# 2. Strategy Pattern (策略模式 - 統一介面契約)
# ==========================================
class CalculationStrategy(ABC, Generic[TInput]):
    @abstractmethod
    def calculate(self, hp: int, payload: TInput) -> str:
        raise NotImplementedError


class CalculateTimeStrategy(CalculationStrategy[PowerInput]):
    def calculate(self, hp: int, payload: PowerInput) -> str:
        if hp <= 0:
            raise ValueError("蘑菇血量必須大於 0")
        if payload.power <= 0:
            raise ValueError("戰力必須大於 0")

        # 遊戲戰鬥時間公式：秒數 = ceil((血量 * 100) / 戰力)
        total_seconds = math.ceil((hp * 100) / payload.power)
        hours, remainder = divmod(total_seconds, 3600)
        minutes, seconds = divmod(remainder, 60)

        parts: List[str] = []
        if hours > 0:
            parts.append(f"{hours} 小時")
        if minutes > 0:
            parts.append(f"{minutes} 分鐘")
        if seconds > 0 or not parts:
            parts.append(f"{seconds} 秒")
        return f"預估打完時間：{' '.join(parts)}"


class CalculateMaxPowerStrategy(CalculationStrategy[DurationInput]):
    def calculate(self, hp: int, payload: DurationInput) -> str:
        if hp <= 0:
            raise ValueError("蘑菇血量必須大於 0")
        if payload.hours < 0 or payload.minutes < 0:
            raise ValueError("小時與分鐘不能為負數")
        if payload.total_minutes <= 0:
            raise ValueError("總時間必須大於 0 分鐘")

        # 無條件捨去以確保戰鬥時間「至少」達到目標耗時
        target_seconds = payload.total_minutes * 60
        max_power = math.floor((hp * 100) / target_seconds)

        time_parts: List[str] = []
        if payload.hours > 0:
            time_parts.append(f"{payload.hours} 小時")
        if payload.minutes > 0:
            time_parts.append(f"{payload.minutes} 分鐘")
        time_str = " ".join(time_parts)
        return f"為確保打滿 {time_str}，總戰力請控制在：【 {max_power:,} 】(含) 以下"


# ==========================================
# 3. View & Controller (Streamlit / stlite 介面層)
# ==========================================
USAGE_GUIDE_MARKDOWN = textwrap.dedent(
    """
    #### 這個計算器可以幫你做什麼？
    - **⏱️ 算時間**：輸入你（或場上大家合計）的 **總戰力**，立刻算出還要打多久。
    - **🛡️ 算戰力（卡菇／跨日專用）**：想讓蘑菇撐到明天或指定時間再打完，輸入想打的 **小時與分鐘**，幫你算出 **總戰力最高不能超過多少**。

    #### 三步驟快速上手
    1. **選蘑菇**：先選類型（普通／大型／元素／活動），再選顏色或血量。
       - *小提示：平日活動菇通常是 `648,000`，週末巨大活動菇是 `3,456,000`，部分活動變體為 `676,000`。*
    2. **選模式**：想看「要打多久」選第一個；想看「戰力要壓在多少以下」選第二個。
    3. **輸入數字按計算**：填好數值，按下 **🚀 開始計算** 就完成！

    #### 💡 舉個例子（一看就懂）
    假設現在是 **晚上 8 點**，你想讓一顆 **一般活動蘑菇（648,000）** 撐滿 **4 小時**，等到半夜 12 點跨日後再打完：
    - 步驟 1：主分類選 `活動` ➔ 血量選 `一般活動蘑菇 (血量: 648,000)`
    - 步驟 2：模式選 `🛡️ 算戰力 (輸入想卡的耗時)`
    - 步驟 3：輸入 `4 小時 0 分鐘` ➔ 按計算，會算出 **4,500**
    - 👉 派皮克敏時把總戰力控制在 **4,500 以下**，就能穩穩撐過 4 小時！
    """
).strip()

HIDE_ST_STYLE = textwrap.dedent(
    """
    <style>
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}
    </style>
    """
).strip()


def render_usage_guide(st) -> None:
    st.caption("第一次用、或想「卡時間跨日」打菇？點開下方教學 30 秒就懂 👇")
    with st.expander("📖 怎麼用這個計算器？（點我展開教學）", expanded=False):
        st.markdown(USAGE_GUIDE_MARKDOWN)


def render_app() -> None:
    import streamlit as st

    st.set_page_config(
        page_title="Pikmin Bloom 蘑菇戰鬥計算器",
        page_icon="🍄",
        layout="centered",
    )
    st.markdown(HIDE_ST_STYLE, unsafe_allow_html=True)

    st.title("🍄 Pikmin Bloom 戰鬥計算器")
    render_usage_guide(st)
    st.markdown("---")

    repo = MushroomRepository()
    categories = repo.get_categories()

    st.subheader("1. 選擇蘑菇目標 🎯")
    category = st.selectbox("主分類", categories)
    mushrooms = repo.get_by_category(category)

    mushroom_options = {m.display_label(): m for m in mushrooms}
    selected_display = st.selectbox("次分類 / 血量", list(mushroom_options.keys()))
    selected_mushroom = mushroom_options[selected_display]

    st.markdown("<br>", unsafe_allow_html=True)
    st.subheader("2. 選擇計算模式 ⚙️")
    mode = st.radio(
        "模式",
        ["⏱️ 算時間 (輸入目前總戰力)", "🛡️ 算戰力 (輸入想卡的耗時)"],
        label_visibility="collapsed",
    )

    st.markdown("<br>", unsafe_allow_html=True)
    st.subheader("3. 數值與結果 📝")

    if mode.startswith("⏱️"):
        power = st.number_input("請輸入目前總戰力", min_value=1, value=1000, step=100)
        if st.button("🚀 開始計算", use_container_width=True):
            try:
                strategy = CalculateTimeStrategy()
                result = strategy.calculate(selected_mushroom.hp, PowerInput(power=int(power)))
                st.success(result)
            except ValueError as err:
                st.error(f"⚠️ {err}")
    else:
        col1, col2 = st.columns(2)
        with col1:
            hours = st.number_input("小時", min_value=0, value=4, step=1)
        with col2:
            minutes = st.number_input("分鐘", min_value=0, max_value=59, value=0, step=5)

        if st.button("🚀 開始計算", use_container_width=True):
            try:
                strategy = CalculateMaxPowerStrategy()
                result = strategy.calculate(
                    selected_mushroom.hp,
                    DurationInput(hours=int(hours), minutes=int(minutes)),
                )
                st.warning(result)
            except ValueError as err:
                st.error(f"⚠️ {err}")


if __name__ == "__main__":
    render_app()
