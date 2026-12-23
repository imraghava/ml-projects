"""In-article figures for 'Is AI Changing Our Brains?' (1600x900 PNG, white surface).
Numbers come from the studies' published abstracts; see the Sources list in the post."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import FancyBboxPatch

for f in font_manager.findSystemFonts():
    if "Inter" in f:
        font_manager.fontManager.addfont(f)
plt.rcParams.update({"font.family": "Inter", "font.size": 20, "axes.edgecolor": "#cccccc",
                     "axes.labelcolor": "#191919", "xtick.color": "#666666", "ytick.color": "#666666"})
TEXT, MUTED, GRID = "#191919", "#666666", "#e6e6e6"
BASE, TUTOR, GRAY = "#f47230", "#257de0", "#9c9c9c"
SRC = "Source: "

def frame(title, subtitle, source):
    fig = plt.figure(figsize=(16, 9), dpi=100, facecolor="white")
    fig.text(0.06, 0.92, title, fontsize=38, fontweight="bold", color=TEXT, va="top")
    fig.text(0.06, 0.835, subtitle, fontsize=22, color=MUTED, va="top")
    fig.text(0.06, 0.04, SRC + source, fontsize=15, color=MUTED)
    fig.text(0.94, 0.04, "midwaythoughts.com", fontsize=15, color=MUTED, ha="right")
    return fig

def rounded_bars(ax, xs, vals, width, color):
    for x, v in zip(xs, vals):
        h = v if abs(v) > 0.5 else (0.6 if v >= 0 else -0.6)
        ax.add_patch(FancyBboxPatch((x - width / 2, min(0, h)), width, abs(h),
                                    boxstyle="round,pad=0,rounding_size=0.04", mutation_aspect=40,
                                    fc=color, ec="white", lw=2))

# 1. Turkish high-school RCT (Bastani et al., PNAS 2025)
fig = frame("AI as a crutch vs. AI as a coach",
            "Math scores vs. students with only textbooks and notes (randomised trial, ~1,000 students)",
            "Bastani et al., PNAS 2025, “Generative AI without guardrails can harm learning”")
ax = fig.add_axes([0.08, 0.2, 0.86, 0.56])
groups = ["During practice\n(AI available)", "On the exam\n(no AI)"]
base, tutor = [48, -17], [127, 0]
w = 0.34
xb, xt = [0 - w / 2 - 0.02, 1 - w / 2 - 0.02], [0 + w / 2 + 0.02, 1 + w / 2 + 0.02]
rounded_bars(ax, xb, base, w, BASE)
rounded_bars(ax, xt, tutor, w, TUTOR)
for x, v in zip(xb, base):
    ax.text(x, v + (5 if v >= 0 else -5), f"{v:+d}%", ha="center", va="bottom" if v >= 0 else "top",
            fontsize=24, fontweight="bold", color=TEXT)
for x, v, lab in zip(xt, tutor, ["+127%", "about the same"]):
    ax.text(x, v + 5, lab, ha="center", va="bottom", fontsize=24 if v else 20, fontweight="bold", color=TEXT)
ax.axhline(0, color="#888888", lw=1.5)
ax.set_xlim(-0.6, 1.6); ax.set_ylim(-40, 150)
ax.set_xticks([0, 1], groups, fontsize=22, color=TEXT)
ax.set_yticks([-25, 0, 25, 50, 75, 100, 125], [f"{t:+d}%" if t else "0" for t in [-25, 0, 25, 50, 75, 100, 125]])
ax.yaxis.grid(True, color=GRID); ax.set_axisbelow(True)
for s in ("top", "right", "left"): ax.spines[s].set_visible(False)
ax.spines["bottom"].set_visible(False); ax.tick_params(length=0)
ax.legend(handles=[plt.Rectangle((0, 0), 1, 1, fc=BASE), plt.Rectangle((0, 0), 1, 1, fc=TUTOR)],
          labels=["Plain ChatGPT-style assistant", "AI tutor that gives hints, not answers"],
          loc="upper right", frameon=False, fontsize=20)
fig.savefig("fig-ai-crutch-vs-coach.png"); plt.close(fig)

# 2. Harvard AI tutor RCT (Kestin et al., Scientific Reports 2025)
fig = frame("Students learned more from a well-designed AI tutor",
            "Harvard intro physics: median post-test score after one lesson (higher is better)",
            "Kestin et al., Scientific Reports 2025, “AI tutoring outperforms in-class active learning”")
ax = fig.add_axes([0.26, 0.24, 0.64, 0.5])
labels = ["In-class active learning\n(75-minute class)", "AI tutor\n(median 49 minutes)"]
vals, cols = [3.5, 4.5], [GRAY, TUTOR]
for i, (v, c) in enumerate(zip(vals, cols)):
    ax.add_patch(FancyBboxPatch((0, i - 0.3), v, 0.6, boxstyle="round,pad=0,rounding_size=0.06",
                                mutation_aspect=0.15, fc=c, ec="white", lw=2))
    ax.text(v + 0.08, i, f"{v}", va="center", fontsize=30, fontweight="bold", color=TEXT)
ax.set_yticks([0, 1], labels, fontsize=21, color=TEXT)
ax.set_xlim(0, 5.4); ax.set_ylim(-0.6, 1.6)
ax.set_xticks([0, 1, 2, 3, 4, 5]); ax.xaxis.grid(True, color=GRID); ax.set_axisbelow(True)
for s in ("top", "right", "left", "bottom"): ax.spines[s].set_visible(False)
ax.tick_params(length=0)
fig.text(0.06, 0.12, "The authors report median learning gains more than double the in-class group. Randomised crossover design;",
         fontsize=17, color=TEXT)
fig.text(0.06, 0.085, "they caution the result won't hold in every setting.", fontsize=17, color=TEXT)
fig.savefig("fig-ai-tutor-harvard.png"); plt.close(fig)

# 3. MIT EEG study design (Kosmyna et al., 2025 preprint) - a diagram, no invented numbers
fig = frame("“Your Brain on ChatGPT”: how the MIT study worked",
            "54 people wrote essays in three groups while EEG measured connections across the brain",
            "Kosmyna et al., MIT Media Lab, 2025 (preprint, small sample)")
ax = fig.add_axes([0, 0.17, 1, 0.62]); ax.axis("off"); ax.set_xlim(0, 16); ax.set_ylim(0, 6.8)
cards = [("Brain only", "no tools", "Strongest, most widespread\nbrain connectivity", "#00b894"),
         ("Search engine", "e.g. Google", "Moderate engagement", GRAY),
         ("ChatGPT", "AI writes with you", "Weakest connectivity;\nleast ownership; trouble\nquoting their own essay", BASE)]
for i, (name, sub, result, col) in enumerate(cards):
    x = 1 + i * 4.9
    ax.add_patch(FancyBboxPatch((x, 0.5), 4.3, 5.6, boxstyle="round,pad=0,rounding_size=0.3",
                                fc="#f7f7f7", ec=col, lw=4))
    ax.text(x + 2.15, 5.3, name, ha="center", fontsize=30, fontweight="bold", color=TEXT)
    ax.text(x + 2.15, 4.6, sub, ha="center", fontsize=19, color=MUTED)
    ax.plot([x + 0.5, x + 3.8], [4.1, 4.1], color="#dddddd", lw=2)
    ax.text(x + 2.15, 2.4, result, ha="center", va="center", fontsize=21, color=TEXT, linespacing=1.4)
fig.text(0.06, 0.115, "Session 4: groups swapped. Those who switched from ChatGPT to writing alone still showed weaker connectivity.",
         fontsize=17, color=TEXT)
fig.savefig("fig-mit-eeg-study.png"); plt.close(fig)

# 4. Five habits card
fig = frame("5 habits to use AI without losing your edge",
            "What the research suggests: let AI make you think, not stop thinking", "the studies cited in this article")
ax = fig.add_axes([0, 0.08, 1, 0.72]); ax.axis("off"); ax.set_xlim(0, 16); ax.set_ylim(0, 7.2)
habits = [("Think first, then ask", "Draft, outline or guess before you open the chatbot"),
          ("Ask for hints, not answers", "“Don’t solve it. Give me the next hint.”"),
          ("Check one thing every time", "A fact, a number or a line of code"),
          ("Keep a few skills manual", "Navigate, write and calculate on your own sometimes"),
          ("Don’t outsource connection", "Prepare with AI, then talk to a real person")]
for i, (h, d) in enumerate(habits):
    y = 6.4 - i * 1.4
    ax.add_patch(plt.Circle((1.4, y), 0.48, color=TUTOR))
    ax.text(1.4, y - 0.03, str(i + 1), ha="center", va="center", fontsize=26, fontweight="bold", color="white")
    ax.text(2.3, y + 0.22, h, va="center", fontsize=26, fontweight="bold", color=TEXT)
    ax.text(2.3, y - 0.36, d, va="center", fontsize=19, color=MUTED)
fig.savefig("fig-five-habits.png"); plt.close(fig)
print("ok")
