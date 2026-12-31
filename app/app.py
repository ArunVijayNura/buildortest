"""BuildOrTest demo.  streamlit run app/app.py"""

import sys
from dataclasses import replace
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from buildortest.plan import DEFAULT, plan, score  # noqa: E402
from buildortest.simulate import WORLDS  # noqa: E402

BLUE, ORANGE, GREY = "#257de0", "#f47230", "#c2c2c2"
EXAMPLE = pd.DataFrame(
    [
        ["Shorter sign-up", 80, 2.0, 80, 5, 1.0],
        ["AI chat helper", 60, 6.0, 50, 14, 2.0],
        ["Save for later", 45, 1.5, 100, 2, 0.8],
        ["New home page", 120, 1.0, 50, 8, 1.0],
        ["Weekly summary email", 50, 1.2, 80, 1.5, 1.0],
        ["Invite a friend", 30, 4.0, 50, 6, 0.8],
        ["Faster search", 90, 1.5, 100, 7, 3.5],
        ["Dark mode", 70, 0.4, 100, 3, 0.5],
    ],
    columns=["idea", "reach", "impact", "confidence", "effort", "test_weeks"],
)
st.set_page_config(page_title="BuildOrTest", page_icon="🧭", layout="wide")
st.title("🧭 BuildOrTest")
st.markdown("**Build it now, or test it first?** RICE gives you an order. This also says which ideas need a cheap test before anyone builds them.")
st.caption("The example ideas are made up. Edit the table or add your own.")
tab_plan, tab_score = st.tabs(["Plan a quarter", "How good is it?"])


def tidy(fig: go.Figure, title: str, height: int) -> go.Figure:
    fig.update_layout(
        title=title,
        height=height,
        plot_bgcolor="#ffffff",
        font_color="#191919",
        margin={"l": 10, "r": 30, "t": 50, "b": 10},
        legend={"orientation": "h", "y": -0.2},
    )
    fig.update_xaxes(gridcolor="#e7e7e7", zeroline=False)
    fig.update_yaxes(gridcolor="#e7e7e7", zeroline=False)
    return fig


def bars(values: pd.Series, title: str, main: str, fmt: str, height: int = 280) -> None:
    fig = go.Figure(
        go.Bar(
            x=values,
            y=values.index,
            orientation="h",
            width=0.6,
            marker_color=[BLUE if i == main else GREY for i in values.index],
            text=[format(v, fmt) for v in values],
            textposition="outside",
            cliponaxis=False,
            hovertemplate="%{y}: %{text}<extra></extra>",
        )
    )
    tidy(fig, title, height)
    low, high = min(values.min(), 0), max(values.max(), 0)
    room = (high - low) * 0.15
    fig.update_xaxes(range=[low - (room if low < 0 else 0), high + room], tickformat=".0%" if "%" in fmt else None)
    fig.update_yaxes(autorange="reversed", showgrid=False)
    st.plotly_chart(fig, width="stretch")


with tab_plan:
    with st.expander("Your team's track record", expanded=True):
        a, b, c, d, e = st.columns(5)
        base = a.slider("Launches that work", 10, 70, 35, format="%d%%", help="Share of past launches that moved the number they were meant to move")
        over = b.slider("Real build time against plan", 1.0, 2.5, 1.3, 0.1, format="%.1fx")
        good = c.slider("Test says yes to a good idea", 50, 95, 80, format="%d%%")
        bad = d.slider("Test says yes to a bad idea", 5, 50, 15, format="%d%%")
        weeks = e.number_input("Person-weeks this quarter", 5, 400, 25)
    rates = {k: min(v / 0.35 * base / 100, 0.95) for k, v in DEFAULT.win_rate.items()}
    record = replace(DEFAULT, win_rate=rates, overrun=over, yes_if_good=good / 100, yes_if_bad=bad / 100)
    ideas = st.data_editor(
        EXAMPLE,
        num_rows="dynamic",
        hide_index=True,
        width="stretch",
        column_config={
            "idea": "Idea",
            "reach": st.column_config.NumberColumn("Reach (thousand users)", min_value=0),
            "impact": st.column_config.NumberColumn("Guessed lift (%)", min_value=0),
            "confidence": st.column_config.SelectboxColumn("Confidence (%)", options=[50, 80, 100]),
            "effort": st.column_config.NumberColumn("Build weeks", min_value=0),
            "test_weeks": st.column_config.NumberColumn(
                "Test weeks", min_value=0, help="A fake door, a prototype with ten users, or a tiny A/B test"
            ),
        },
    )
    try:
        out = plan(ideas.dropna(how="all"), weeks, record)
    except ValueError as err:
        st.error(f"{err} Showing the example instead.")
        out = plan(EXAMPLE, weeks, record)
    out["rice_rank"] = out["rice"].rank(ascending=False).astype(int)
    st.subheader("Your quarter")
    named = {s: ", ".join(out.loc[out["step"] == s, "idea"].astype(str)) or "none" for s in ("Test first", "Build now", "Not this quarter")}
    st.markdown("  \n".join(f"**{k}:** {v}" for k, v in named.items()))
    view = pd.DataFrame(
        {
            "Idea": out["idea"],
            "Next step": out["step"],
            "RICE rank": out["rice_rank"],
            "Chance it works": 100 * out["win"],
            "After a yes": [100 * w if s == "Test first" else None for w, s in zip(out["win_after_yes"], out["step"], strict=True)],
            "Likely build weeks": out["weeks"],
            "Test only if shorter than": out["test_pays_below"].clip(lower=0),
            "Weeks set aside": out["planned_weeks"],
        }
    )
    st.dataframe(
        view,
        hide_index=True,
        width="stretch",
        column_config={
            **{k: st.column_config.NumberColumn(format="%.0f%%") for k in ("Chance it works", "After a yes")},
            **{k: st.column_config.NumberColumn(format="%.1f") for k in ("Likely build weeks", "Weeks set aside")},
            "Test only if shorter than": st.column_config.NumberColumn(format="%.1f weeks"),
        },
    )
    s = score(out[["idea", "reach", "impact", "confidence", "effort", "test_weeks"]], record)
    fig = go.Figure()
    fig.add_bar(
        y=s["idea"], x=s["build_now"], orientation="h", name="Build now", marker_color=GREY, hovertemplate="%{y}, build now: %{x:.1f}<extra></extra>"
    )
    fig.add_bar(
        y=s["idea"],
        x=s["test_first"],
        orientation="h",
        name="Test first",
        marker_color=BLUE,
        hovertemplate="%{y}, test first: %{x:.1f}<extra></extra>",
    )
    tidy(fig, "Expected value for each week of work", 120 + 45 * len(s))
    fig.update_yaxes(autorange="reversed", showgrid=False)
    st.plotly_chart(fig, width="stretch")
    st.caption("Weeks for a tested idea include its test, plus the build weeks times the chance that the test says yes.")

with tab_score:
    res = pd.read_csv(ROOT / "data/results.csv")
    pick = st.selectbox("Test", list(WORLDS))
    r = res[res["world"] == pick].set_index("rule")
    st.markdown("2,000 made-up teams, 30 ideas each, 40 person-weeks. The true value of every idea is known.")
    a, b = st.columns(2)
    with a:
        bars(r["against_rice"].drop(["RICE", "Perfect knowledge"]), "Value delivered, against RICE", "BuildOrTest", "+.1%", 300)
    with b:
        bars(r["wasted"].drop("Perfect knowledge"), "Weeks spent building things that did not work", "BuildOrTest", ".0f", 300)
    show = r[["gain", "built", "tested", "wasted", "beats_rice"]].mul([1, 1, 1, 1, 100]).reset_index()
    show.loc[show["rule"] == "RICE", "beats_rice"] = None
    show.columns = ["Rule", "Value", "Weeks building", "Weeks testing", "Weeks wasted", "Teams that did better than RICE"]
    st.dataframe(
        show,
        hide_index=True,
        width="stretch",
        column_config={
            **{k: st.column_config.NumberColumn(format="%.0f") for k in ("Value", "Weeks building", "Weeks testing", "Weeks wasted")},
            "Teams that did better than RICE": st.column_config.NumberColumn(format="%.0f%%"),
        },
    )
    st.markdown(
        "- **Testing first did not find more value than RICE.** It stopped teams from building things nobody needed.\n"
        "- **Skip the test when it is slow or often wrong.** Pick those tests above to see the loss.\n"
        "- **It pays most when few ideas work.**"
    )
