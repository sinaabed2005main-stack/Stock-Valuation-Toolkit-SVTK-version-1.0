# Comprehensive Stock Valuation Toolkit (Clean Start, No Defaults)
import tkinter as tk
from tkinter import ttk, messagebox
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import numpy as np
import statistics
import json
import os
import sys
from datetime import datetime
from pathlib import Path

# ================== Path Helper (Desktop/history) ==================
def get_app_path():
    desktop = Path.home() / "Desktop"
    history_dir = desktop / "history"
    history_dir.mkdir(parents=True, exist_ok=True)
    return str(history_dir)

# ================== Graphical Settings ==================
BG_COLOR = "#121926"
FG_COLOR = "#E0E6ED"
ACCENT_COLOR = "#D4AF37"
GREEN_COLOR = "#00C49A"
RED_COLOR = "#E05555"
YELLOW_COLOR = "#E0B94A"
ENTRY_BG = "#1E2A38"
FONT_LARGE = ("Segoe UI", 18, "bold")
FONT_MEDIUM = ("Segoe UI", 12)
FONT_SMALL = ("Segoe UI", 10)

model_results = {}
VALUATION_MODELS = ["DDM General", "Gordon", "Two-Stage", "P/E", "P/S", "P/B", "P/CF"]

widgets = {}

def clear_frame(frame):
    for widget in frame.winfo_children():
        widget.destroy()

# ================== Tab 1: General DDM ==================
def calculate_ddm_general():
    try:
        r = float(widgets['entry_r_gen'].get())
        raw = widgets['text_dividends'].get("1.0", tk.END).strip()
        if not raw: raise ValueError("Please enter dividends.")
        divs = [float(x) for x in raw.splitlines() if x.strip()]
        if not divs: raise ValueError("Enter at least one dividend.")
        if r <= 0: raise ValueError("Discount rate must be positive.")
        fv = sum(d / (1 + r) ** t for t, d in enumerate(divs, 1))
        lbl_result_gen.config(text=f"Intrinsic Value: {fv:,.4f}")
        model_results["DDM General"] = fv
        plot_general()
    except ValueError as e:
        messagebox.showerror("Error", str(e))

def plot_general():
    clear_frame(frame_plot_gen)
    try:
        r = float(widgets['entry_r_gen'].get())
        raw = widgets['text_dividends'].get("1.0", tk.END).strip()
        divs = [float(x) for x in raw.splitlines() if x.strip()]
        if not divs: return
        years = np.arange(1, len(divs)+1)
        cum = np.cumsum(divs / (1 + r) ** years)
        fig = Figure(figsize=(5.2, 3.2), dpi=100, facecolor=BG_COLOR)
        ax = fig.add_subplot(111); ax.set_facecolor(BG_COLOR)
        ax.plot(years, cum, marker='o', color=GREEN_COLOR, linewidth=2.5)
        ax.set_title('Year', color=FG_COLOR, fontsize=12, fontweight='bold')
        ax.set_ylabel('Intrinsic Value', color=FG_COLOR, fontsize=11, fontweight='bold')
        ax.grid(True, linestyle='--', alpha=0.3, color='white')
        ax.tick_params(colors=FG_COLOR, labelsize=8)
        for s in ax.spines.values(): s.set_color(FG_COLOR)
        canvas = FigureCanvasTkAgg(fig, master=frame_plot_gen)
        canvas.draw(); canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
    except Exception as e:
        messagebox.showerror("Plot Error", str(e))

# ================== Tab 2: Gordon ==================
def calculate_gordon():
    try:
        D0 = float(widgets['entry_D0'].get())
        r = float(widgets['entry_r_gord'].get())
        g = float(widgets['entry_g'].get())
        if D0 <= 0: raise ValueError("D0 must be positive.")
        if r <= g: raise ValueError("r must be greater than g.")
        if r <= 0: raise ValueError("Discount rate must be positive.")
        P0 = D0 * (1 + g) / (r - g)
        lbl_result_gord.config(text=f"Intrinsic Value: {P0:,.4f}")
        model_results["Gordon"] = P0
        plot_sensitivity()
    except ValueError as e:
        messagebox.showerror("Error", str(e))

def plot_sensitivity():
    clear_frame(frame_plot_gord)
    try:
        D0 = float(widgets['entry_D0'].get())
        r = float(widgets['entry_r_gord'].get())
        g_current = float(widgets['entry_g'].get())
        g_vals = np.linspace(0, r - 0.001, 100)
        P_vals = D0 * (1 + g_vals) / (r - g_vals)
        fig = Figure(figsize=(5.2, 3.2), dpi=100, facecolor=BG_COLOR)
        ax = fig.add_subplot(111); ax.set_facecolor(BG_COLOR)
        ax.plot(g_vals * 100, P_vals, color=GREEN_COLOR, linewidth=2.5)
        ax.axvline(x=g_current*100, color=ACCENT_COLOR, linestyle='--', linewidth=1.5)
        ax.set_xlabel('Growth Rate (%)', color=FG_COLOR, fontsize=11)
        ax.set_ylabel('Intrinsic Value', color=FG_COLOR, fontsize=11)
        ax.set_title('Sensitivity to g', color=FG_COLOR, fontsize=12, fontweight='bold')
        ax.grid(True, linestyle='--', alpha=0.3, color='white')
        ax.tick_params(colors=FG_COLOR, labelsize=8)
        for s in ax.spines.values(): s.set_color(FG_COLOR)
        canvas = FigureCanvasTkAgg(fig, master=frame_plot_gord)
        canvas.draw(); canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
    except Exception as e:
        messagebox.showerror("Plot Error", str(e))

# ================== Tab 3: Growth Estimator ==================
def historical_g():
    try:
        raw = widgets['text_hist'].get("1.0", tk.END).strip()
        if not raw: raise ValueError("Enter historical DPS.")
        dps = [float(x) for x in raw.splitlines() if x.strip()]
        if len(dps) < 2: raise ValueError("Need at least two values.")
        if any(d <= 0 for d in dps): raise ValueError("All DPS must be positive.")
        g = (dps[-1] / dps[0]) ** (1/(len(dps)-1)) - 1
        lbl_hist_result.config(text=f"Estimated g: {g*100:.2f}%")
        return g
    except Exception as e:
        messagebox.showerror("Historical Error", str(e))
        return None

def sustainable_g():
    try:
        roe = float(widgets['entry_roe'].get())
        payout = float(widgets['entry_payout'].get())
        if not 0 <= payout <= 1: raise ValueError("Payout ratio must be between 0 and 1.")
        if roe <= 0: raise ValueError("ROE must be positive.")
        g = roe * (1 - payout)
        lbl_sus_result.config(text=f"Estimated g: {g*100:.2f}%")
        return g
    except ValueError as e:
        messagebox.showerror("Sustainable Error", str(e))
        return None

def implied_g():
    try:
        price = float(widgets['entry_price'].get())
        D1 = float(widgets['entry_D1_implied'].get())
        r = float(widgets['entry_r_implied'].get())
        if price <= 0 or D1 <= 0: raise ValueError("Price and D1 must be positive.")
        g = r - (D1 / price)
        lbl_impl_result.config(text=f"Estimated g: {g*100:.2f}%")
        return g
    except ValueError as e:
        messagebox.showerror("Implied Error", str(e))
        return None

def use_this_g(g_value, tab_index):
    if g_value is None: return
    widgets['entry_g'].delete(0, tk.END)
    widgets['entry_g'].insert(0, f"{g_value:.6f}")
    notebook.select(tab_index)

# ================== Tab 4: Two-Stage DDM ==================
def calculate_two_stage():
    try:
        D0 = float(widgets['entry_D0_2s'].get())
        r = float(widgets['entry_r_2s'].get())
        g1 = float(widgets['entry_g1'].get())
        n = int(float(widgets['entry_n'].get()))
        g2 = float(widgets['entry_g2'].get())
        if D0 <= 0: raise ValueError("D0 must be positive.")
        if n <= 0: raise ValueError("Number of years must be positive.")
        if r <= g2: raise ValueError("r must be greater than g2.")
        if r <= 0: raise ValueError("Discount rate must be positive.")
        t = np.arange(1, n+1)
        dividends = D0 * (1 + g1) ** t
        pv_divs = np.sum(dividends / (1 + r) ** t)
        terminal_value = dividends[-1] * (1 + g2) / (r - g2)
        total = pv_divs + terminal_value / (1 + r) ** n
        lbl_result_2s.config(text=f"Intrinsic Value: {total:,.4f}")
        model_results["Two-Stage"] = total
        plot_two_stage()
    except ValueError as e:
        messagebox.showerror("Input Error", str(e))

def plot_two_stage():
    clear_frame(frame_plot_2s)
    try:
        D0 = float(widgets['entry_D0_2s'].get())
        r = float(widgets['entry_r_2s'].get())
        g1 = float(widgets['entry_g1'].get())
        n = int(float(widgets['entry_n'].get()))
        g2 = float(widgets['entry_g2'].get())
        t = np.arange(1, n+1)
        dividends = D0 * (1 + g1) ** t
        pv_divs = dividends / (1 + r) ** t
        cum = np.cumsum(pv_divs)
        terminal = dividends[-1] * (1 + g2) / (r - g2)
        total = cum[-1] + terminal / (1 + r) ** n
        fig = Figure(figsize=(5.2, 3.2), dpi=100, facecolor=BG_COLOR)
        ax = fig.add_subplot(111); ax.set_facecolor(BG_COLOR)
        ax.plot(t, cum, marker='o', color=GREEN_COLOR, linewidth=2.5, label='Cumulative PV')
        ax.scatter(n, total, color=ACCENT_COLOR, s=80, label=f'Total = {total:.3f}')
        ax.set_xlabel('Year', color=FG_COLOR, fontsize=11)
        ax.set_ylabel('Intrinsic Value', color=FG_COLOR, fontsize=11)
        ax.set_title('Two-Stage DDM', color=FG_COLOR, fontsize=12, fontweight='bold')
        ax.grid(True, linestyle='--', alpha=0.3, color='white')
        ax.tick_params(colors=FG_COLOR, labelsize=8)
        for s in ax.spines.values(): s.set_color(FG_COLOR)
        ax.legend(facecolor=BG_COLOR, edgecolor=FG_COLOR, labelcolor=FG_COLOR, fontsize=8)
        canvas = FigureCanvasTkAgg(fig, master=frame_plot_2s)
        canvas.draw(); canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
    except Exception as e:
        messagebox.showerror("Plot Error", str(e))

# ================== Tab 5: P/E ==================
def calculate_pe():
    try:
        eps = float(widgets['entry_eps'].get())
        if eps <= 0: raise ValueError("EPS must be positive.")
        method = pe_method.get()
        if method == 1:
            raw = widgets['text_pe_peers'].get("1.0", tk.END).strip()
            if not raw: raise ValueError("Enter peer P/E values.")
            pe_list = [float(x) for x in raw.splitlines() if x.strip()]
            if any(x <= 0 for x in pe_list): raise ValueError("P/E must be positive.")
            if len(pe_list) < 2: raise ValueError("Need at least two P/E values.")
            pe = statistics.median(pe_list)
            lbl_pe_result.config(text=f"Fair Price: {eps * pe:,.4f}  (Median P/E = {pe:.2f})")
        else:
            payout = float(widgets['entry_payout_pe'].get())
            r = float(widgets['entry_r_pe'].get())
            g = float(widgets['entry_g_pe'].get())
            if not 0 <= payout <= 1: raise ValueError("Payout ratio must be between 0 and 1.")
            if r <= g: raise ValueError("r must be greater than g.")
            if r <= 0: raise ValueError("Discount rate must be positive.")
            pe = payout / (r - g)
            lbl_pe_result.config(text=f"Fair Price: {eps * pe:,.4f}  (Justified P/E = {pe:.2f})")
        model_results["P/E"] = eps * pe
    except ValueError as e:
        messagebox.showerror("Input Error", str(e))

# ================== Tab 6: P/S ==================
def calculate_ps():
    try:
        s = float(widgets['entry_sales'].get())
        if s <= 0: raise ValueError("Sales per share must be positive.")
        method = ps_method.get()
        if method == 1:
            raw = widgets['text_ps_peers'].get("1.0", tk.END).strip()
            if not raw: raise ValueError("Enter peer P/S values.")
            ps_list = [float(x) for x in raw.splitlines() if x.strip()]
            if any(x <= 0 for x in ps_list): raise ValueError("P/S must be positive.")
            if len(ps_list) < 2: raise ValueError("Need at least two P/S values.")
            ps_ratio = statistics.median(ps_list)
            lbl_ps_result.config(text=f"Fair Price: {s * ps_ratio:,.4f}  (Median P/S = {ps_ratio:.2f})")
        else:
            net_margin = float(widgets['entry_ps_margin'].get())
            payout = float(widgets['entry_payout_ps'].get())
            r = float(widgets['entry_r_ps'].get())
            g = float(widgets['entry_g_ps'].get())
            if not 0 <= payout <= 1: raise ValueError("Payout ratio must be between 0 and 1.")
            if r <= g: raise ValueError("r must be greater than g.")
            if r <= 0: raise ValueError("Discount rate must be positive.")
            if net_margin <= 0: raise ValueError("Net margin must be positive.")
            ps_ratio = (net_margin * payout * (1 + g)) / (r - g)
            lbl_ps_result.config(text=f"Fair Price: {s * ps_ratio:,.4f}  (Justified P/S = {ps_ratio:.2f})")
        model_results["P/S"] = s * ps_ratio
    except ValueError as e:
        messagebox.showerror("Input Error", str(e))

# ================== Tab 7: P/B ==================
def calculate_pb():
    try:
        bvps = float(widgets['entry_bvps'].get())
        if bvps <= 0: raise ValueError("Book value per share must be positive.")
        method = pb_method.get()
        if method == 1:
            raw = widgets['text_pb_peers'].get("1.0", tk.END).strip()
            if not raw: raise ValueError("Enter peer P/B values.")
            pb_list = [float(x) for x in raw.splitlines() if x.strip()]
            if any(x <= 0 for x in pb_list): raise ValueError("P/B must be positive.")
            if len(pb_list) < 2: raise ValueError("Need at least two P/B values.")
            pb = statistics.median(pb_list)
            lbl_pb_result.config(text=f"Fair Price: {bvps * pb:,.4f}  (Median P/B = {pb:.2f})")
        else:
            roe = float(widgets['entry_roe_pb'].get())
            r = float(widgets['entry_r_pb'].get())
            g = float(widgets['entry_g_pb'].get())
            if r <= g: raise ValueError("r must be greater than g.")
            if r <= 0: raise ValueError("Discount rate must be positive.")
            if roe <= 0: raise ValueError("ROE must be positive.")
            if g >= roe: raise ValueError("g must be less than ROE.")
            pb = (roe - g) / (r - g)
            lbl_pb_result.config(text=f"Fair Price: {bvps * pb:,.4f}  (Justified P/B = {pb:.2f})")
        model_results["P/B"] = bvps * pb
    except ValueError as e:
        messagebox.showerror("Input Error", str(e))

# ================== Tab 8: P/CF ==================
def calculate_pcf():
    try:
        cf = float(widgets['entry_cf'].get())
        if cf <= 0: raise ValueError("Cash flow per share must be positive.")
        method = pcf_method.get()
        if method == 1:
            raw = widgets['text_pcf_peers'].get("1.0", tk.END).strip()
            if not raw: raise ValueError("Enter peer P/CF values.")
            pcf_list = [float(x) for x in raw.splitlines() if x.strip()]
            if any(x <= 0 for x in pcf_list): raise ValueError("P/CF must be positive.")
            if len(pcf_list) < 2: raise ValueError("Need at least two P/CF values.")
            pcf = statistics.median(pcf_list)
            lbl_pcf_result.config(text=f"Fair Price: {cf * pcf:,.4f}  (Median P/CF = {pcf:.2f})")
        else:
            payout_cf = float(widgets['entry_payout_cf'].get())
            r = float(widgets['entry_r_cf'].get())
            g = float(widgets['entry_g_cf'].get())
            if not 0 <= payout_cf <= 1: raise ValueError("Payout ratio (D/CF) must be between 0 and 1.")
            if r <= g: raise ValueError("r must be greater than g.")
            if r <= 0: raise ValueError("Discount rate must be positive.")
            pcf = payout_cf / (r - g)
            lbl_pcf_result.config(text=f"Fair Price: {cf * pcf:,.4f}  (Justified P/CF = {pcf:.2f})")
        model_results["P/CF"] = cf * pcf
    except ValueError as e:
        messagebox.showerror("Input Error", str(e))

# ================== Tab 9: Financial Ratios ==================
def plot_health_gauge(health_score, health_text, health_color):
    clear_frame(frame_gauge)
    fig = Figure(figsize=(2.5, 1.2), dpi=100, facecolor=BG_COLOR)
    ax = fig.add_subplot(111)
    ax.set_facecolor(BG_COLOR)
    ax.set_xlim(-3, 3)
    ax.set_ylim(0, 1)
    ax.axis('off')
    ax.axvspan(-3, -1, facecolor=RED_COLOR, alpha=0.3)
    ax.axvspan(-1, 1, facecolor=YELLOW_COLOR, alpha=0.3)
    ax.axvspan(1, 3, facecolor=GREEN_COLOR, alpha=0.3)
    ax.barh(0.5, health_score, height=0.6, color=health_color)
    ax.axvline(x=health_score, color='white', linewidth=2, linestyle='-')
    ax.text(health_score, 0.7, f'{health_text}\n({health_score})', color=health_color,
            ha='center', va='bottom', fontweight='bold', fontsize=9)
    canvas = FigureCanvasTkAgg(fig, master=frame_gauge)
    canvas.draw()
    canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

def calculate_ratios():
    try:
        net_income = float(widgets['entry_ni'].get())
        revenue = float(widgets['entry_rev'].get())
        assets = float(widgets['entry_assets'].get())
        equity = float(widgets['entry_equity'].get())
        debt = float(widgets['entry_debt'].get())
        shares = float(widgets['entry_shares'].get())
        if any(x <= 0 for x in [net_income, revenue, assets, equity, shares]):
            raise ValueError("All inputs must be positive.")
        eps = net_income / shares
        roe = net_income / equity
        roa = net_income / assets
        margin = net_income / revenue
        debt_to_equity = debt / equity
        bvps = equity / shares

        if roe > 0.15:
            roe_status = "Good"; roe_color = GREEN_COLOR; roe_score = 1
        elif roe > 0.10:
            roe_status = "Average"; roe_color = YELLOW_COLOR; roe_score = 0
        else:
            roe_status = "Weak"; roe_color = RED_COLOR; roe_score = -1

        if debt_to_equity < 1:
            de_status = "Safe"; de_color = GREEN_COLOR; de_score = 1
        elif debt_to_equity < 2:
            de_status = "Moderate"; de_color = YELLOW_COLOR; de_score = 0
        else:
            de_status = "Risky"; de_color = RED_COLOR; de_score = -1

        if margin > 0.15:
            margin_status = "Good"; margin_color = GREEN_COLOR; margin_score = 1
        elif margin > 0.10:
            margin_status = "Average"; margin_color = YELLOW_COLOR; margin_score = 0
        else:
            margin_status = "Weak"; margin_color = RED_COLOR; margin_score = -1

        if roa > 0.05:
            roa_status = "Good"; roa_color = GREEN_COLOR
        elif roa > 0.03:
            roa_status = "Average"; roa_color = YELLOW_COLOR
        else:
            roa_status = "Weak"; roa_color = RED_COLOR

        lbl_eps.config(text=f"{eps:.2f}")
        lbl_roe.config(text=f"{roe:.2%} ({roe_status})", fg=roe_color)
        lbl_roa.config(text=f"{roa:.2%} ({roa_status})", fg=roa_color)
        lbl_margin.config(text=f"{margin:.2%} ({margin_status})", fg=margin_color)
        lbl_de.config(text=f"{debt_to_equity:.2f} ({de_status})", fg=de_color)
        lbl_bvps.config(text=f"{bvps:.2f}")

        health_score = roe_score + de_score + margin_score
        if health_score >= 2:
            health_text = "Good"; health_color = GREEN_COLOR
        elif health_score >= 0:
            health_text = "Average"; health_color = YELLOW_COLOR
        else:
            health_text = "Poor"; health_color = RED_COLOR

        lbl_health_status.config(text=f"Overall Health: {health_text}", fg=health_color)
        model_results["EPS"] = eps
        model_results["BVPS"] = bvps
        model_results["ROE"] = roe
        model_results["Health_Score"] = health_score
        model_results["Health_Text"] = health_text
        lbl_interpret.config(text=f"ROE: {roe_status}  |  Debt/Equity: {de_status}")
        plot_health_gauge(health_score, health_text, health_color)
    except ValueError as e:
        messagebox.showerror("Input Error", str(e))

# ================== Tab 10: Decision Dashboard ==================
def analyze_decision():
    try:
        market_price = float(widgets['entry_market_price'].get())
        if market_price <= 0:
            raise ValueError("Market price must be positive.")
        threshold = float(widgets['entry_threshold'].get()) / 100.0
        selected_models = [m for m in VALUATION_MODELS if model_vars[m].get() and m in model_results]
        if not selected_models:
            messagebox.showwarning("No models", "Select at least one model that has been calculated.")
            return
        values = [model_results[m] for m in selected_models]
        avg_value = np.mean(values)
        diff_percent = (avg_value - market_price) / market_price * 100
        if diff_percent > threshold:
            base_verdict = "Strong Buy" if diff_percent > 2 * threshold else "Buy"
            base_color = GREEN_COLOR
        elif diff_percent > -threshold:
            base_verdict = "Hold"
            base_color = YELLOW_COLOR
        elif diff_percent > -2 * threshold:
            base_verdict = "Sell"
            base_color = RED_COLOR
        else:
            base_verdict = "Strong Sell"
            base_color = RED_COLOR
        health_msg = ""
        final_verdict = base_verdict
        final_color = base_color
        if "Health_Score" in model_results:
            score = model_results["Health_Score"]
            health_text = model_results["Health_Text"]
            if score < 0:
                downgrade = {"Strong Buy": "Buy", "Buy": "Hold", "Hold": "Sell", "Sell": "Strong Sell", "Strong Sell": "Strong Sell"}
                final_verdict = downgrade[base_verdict]
                final_color = GREEN_COLOR if final_verdict in ("Buy", "Strong Buy") else YELLOW_COLOR if final_verdict == "Hold" else RED_COLOR
                health_msg = f" (Downgraded due to {health_text} financial health)"
            else:
                health_msg = f" (Financial health: {health_text})"
        else:
            health_msg = " (Calculate financial ratios for health check)"
        lbl_verdict.config(text=f"{final_verdict}{health_msg}  ({diff_percent:+.1f}%)", fg=final_color)
        plot_decision(market_price, selected_models, avg_value, threshold)
    except ValueError as e:
        messagebox.showerror("Input Error", str(e))

def plot_decision(market_price, selected_models, avg_value, threshold):
    clear_frame(frame_decision)
    values = [model_results[m] for m in selected_models]
    fig = Figure(figsize=(8.5, 3.8), dpi=100, facecolor=BG_COLOR)
    ax = fig.add_subplot(111); ax.set_facecolor(BG_COLOR)
    x = np.arange(len(selected_models))
    ax.bar(x, values, width=0.6, color=GREEN_COLOR, alpha=0.7, label='Intrinsic Values')
    ax.axhline(y=market_price, color=RED_COLOR, linewidth=2, linestyle='--', label='Market Price')
    upper = market_price * (1 + threshold)
    lower = market_price * (1 - threshold)
    ax.axhspan(market_price, upper, facecolor=GREEN_COLOR, alpha=0.08)
    ax.axhspan(lower, market_price, facecolor=GREEN_COLOR, alpha=0.08)
    if threshold > 0:
        ax.axhline(y=upper, color=GREEN_COLOR, linestyle=':', linewidth=1, alpha=0.6)
        ax.axhline(y=lower, color=RED_COLOR, linestyle=':', linewidth=1, alpha=0.6)
    ax.set_xticks(x)
    ax.set_xticklabels(selected_models, rotation=15, ha='right', color=FG_COLOR, fontsize=9)
    ax.set_ylabel('Price', color=FG_COLOR)
    ax.set_title(f'Decision Dashboard (Avg: {avg_value:.2f})', color=FG_COLOR, fontweight='bold')
    ax.legend(facecolor=BG_COLOR, edgecolor=FG_COLOR, labelcolor=FG_COLOR)
    ax.grid(axis='y', linestyle='--', alpha=0.3, color='white')
    ax.tick_params(colors=FG_COLOR, labelsize=8)
    for spine in ax.spines.values(): spine.set_color(FG_COLOR)
    canvas = FigureCanvasTkAgg(fig, master=frame_decision)
    canvas.draw()
    canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

# ================== Save / Load Logic ==================
HISTORY_FILE = os.path.join(get_app_path(), "history.json")

def save_analysis():
    symbol = widgets['entry_symbol'].get().strip()
    if not symbol:
        messagebox.showerror("Error", "Please enter a stock symbol.")
        return
    inputs = {}
    inputs['entry_r_gen'] = widgets['entry_r_gen'].get()
    inputs['text_dividends'] = widgets['text_dividends'].get("1.0", tk.END).strip()
    inputs['entry_D0'] = widgets['entry_D0'].get()
    inputs['entry_r_gord'] = widgets['entry_r_gord'].get()
    inputs['entry_g'] = widgets['entry_g'].get()
    inputs['text_hist'] = widgets['text_hist'].get("1.0", tk.END).strip()
    inputs['entry_roe'] = widgets['entry_roe'].get()
    inputs['entry_payout'] = widgets['entry_payout'].get()
    inputs['entry_price'] = widgets['entry_price'].get()
    inputs['entry_D1_implied'] = widgets['entry_D1_implied'].get()
    inputs['entry_r_implied'] = widgets['entry_r_implied'].get()
    inputs['entry_D0_2s'] = widgets['entry_D0_2s'].get()
    inputs['entry_r_2s'] = widgets['entry_r_2s'].get()
    inputs['entry_g1'] = widgets['entry_g1'].get()
    inputs['entry_n'] = widgets['entry_n'].get()
    inputs['entry_g2'] = widgets['entry_g2'].get()
    inputs['entry_eps'] = widgets['entry_eps'].get()
    inputs['text_pe_peers'] = widgets['text_pe_peers'].get("1.0", tk.END).strip()
    inputs['entry_payout_pe'] = widgets['entry_payout_pe'].get()
    inputs['entry_r_pe'] = widgets['entry_r_pe'].get()
    inputs['entry_g_pe'] = widgets['entry_g_pe'].get()
    inputs['entry_sales'] = widgets['entry_sales'].get()
    inputs['text_ps_peers'] = widgets['text_ps_peers'].get("1.0", tk.END).strip()
    inputs['entry_ps_margin'] = widgets['entry_ps_margin'].get()
    inputs['entry_payout_ps'] = widgets['entry_payout_ps'].get()
    inputs['entry_r_ps'] = widgets['entry_r_ps'].get()
    inputs['entry_g_ps'] = widgets['entry_g_ps'].get()
    inputs['entry_bvps'] = widgets['entry_bvps'].get()
    inputs['text_pb_peers'] = widgets['text_pb_peers'].get("1.0", tk.END).strip()
    inputs['entry_roe_pb'] = widgets['entry_roe_pb'].get()
    inputs['entry_r_pb'] = widgets['entry_r_pb'].get()
    inputs['entry_g_pb'] = widgets['entry_g_pb'].get()
    inputs['entry_cf'] = widgets['entry_cf'].get()
    inputs['text_pcf_peers'] = widgets['text_pcf_peers'].get("1.0", tk.END).strip()
    inputs['entry_payout_cf'] = widgets['entry_payout_cf'].get()
    inputs['entry_r_cf'] = widgets['entry_r_cf'].get()
    inputs['entry_g_cf'] = widgets['entry_g_cf'].get()
    inputs['entry_ni'] = widgets['entry_ni'].get()
    inputs['entry_rev'] = widgets['entry_rev'].get()
    inputs['entry_assets'] = widgets['entry_assets'].get()
    inputs['entry_equity'] = widgets['entry_equity'].get()
    inputs['entry_debt'] = widgets['entry_debt'].get()
    inputs['entry_shares'] = widgets['entry_shares'].get()
    inputs['entry_market_price'] = widgets['entry_market_price'].get()
    inputs['entry_threshold'] = widgets['entry_threshold'].get()

    record = {
        "symbol": symbol,
        "date": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "inputs": inputs,
        "results": model_results.copy()
    }

    try:
        if os.path.exists(HISTORY_FILE):
            with open(HISTORY_FILE, "r", encoding="utf-8") as f:
                history = json.load(f)
        else:
            history = []
        history.append(record)
        with open(HISTORY_FILE, "w", encoding="utf-8") as f:
            json.dump(history, f, indent=2, ensure_ascii=False)
        messagebox.showinfo("Saved", f"Analysis for {symbol} saved.")
        refresh_history_list()
    except Exception as e:
        messagebox.showerror("Save Error", str(e))

def load_analysis():
    selection = history_combo.get()
    if not selection:
        return
    try:
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            history = json.load(f)
        for rec in history:
            if f"{rec['symbol']} ({rec['date']})" == selection:
                for key, val in rec["inputs"].items():
                    if key in widgets:
                        if key.startswith("text_"):
                            widgets[key].delete("1.0", tk.END)
                            widgets[key].insert("1.0", val)
                        else:
                            widgets[key].delete(0, tk.END)
                            widgets[key].insert(0, val)
                model_results.clear()
                model_results.update(rec["results"])
                notebook.select(9)
                analyze_decision()
                messagebox.showinfo("Loaded", f"Loaded {rec['symbol']} from {rec['date']}")
                return
        messagebox.showwarning("Not found", "Selected analysis not found.")
    except Exception as e:
        messagebox.showerror("Load Error", str(e))

def refresh_history_list():
    history_combo['values'] = []
    if os.path.exists(HISTORY_FILE):
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            history = json.load(f)
        vals = [f"{r['symbol']} ({r['date']})" for r in history]
        history_combo['values'] = vals

# ================== Main Window ==================
root = tk.Tk()
root.title("Stock Valuation Toolkit - Professional Edition")
root.geometry("1000x1050")
root.configure(bg=BG_COLOR)
root.resizable(True, True)

style = ttk.Style()
style.theme_use("clam")
style.configure("TNotebook", background=BG_COLOR, borderwidth=0)
style.configure("TNotebook.Tab", background=ENTRY_BG, foreground=FG_COLOR, font=FONT_MEDIUM, padding=[15,5])
style.map("TNotebook.Tab", background=[("selected", BG_COLOR)], foreground=[("selected", ACCENT_COLOR)])

header = tk.Label(root, text="Stock Valuation Toolkit", font=FONT_LARGE, bg=BG_COLOR, fg=ACCENT_COLOR)
header.pack(pady=(18,6))
sub = tk.Label(root, text="Comprehensive stock analysis with DDM, relative models & financial ratios", font=FONT_SMALL, bg=BG_COLOR, fg=FG_COLOR)
sub.pack(pady=(0,12))

toolbar = tk.Frame(root, bg=BG_COLOR)
toolbar.pack(fill=tk.X, padx=20, pady=(0,5))
tk.Label(toolbar, text="Symbol:", bg=BG_COLOR, fg=FG_COLOR, font=FONT_SMALL).pack(side=tk.LEFT, padx=(0,5))
entry_symbol = tk.Entry(toolbar, width=15, font=FONT_SMALL, bg=ENTRY_BG, fg=FG_COLOR, insertbackground='white')
entry_symbol.pack(side=tk.LEFT, padx=(0,20))
widgets['entry_symbol'] = entry_symbol

btn_save = tk.Button(toolbar, text="💾 Save", command=save_analysis, bg=ACCENT_COLOR, fg=BG_COLOR, font=("Segoe UI",10,"bold"))
btn_save.pack(side=tk.LEFT, padx=5)

tk.Label(toolbar, text="Load:", bg=BG_COLOR, fg=FG_COLOR, font=FONT_SMALL).pack(side=tk.LEFT, padx=(20,5))
history_combo = ttk.Combobox(toolbar, state="readonly", width=30, font=FONT_SMALL)
history_combo.pack(side=tk.LEFT, padx=5)
btn_load = tk.Button(toolbar, text="📂 Load", command=load_analysis, bg=ACCENT_COLOR, fg=BG_COLOR, font=("Segoe UI",10,"bold"))
btn_load.pack(side=tk.LEFT, padx=5)
refresh_history_list()

notebook = ttk.Notebook(root)
notebook.pack(fill=tk.BOTH, expand=True, padx=20, pady=(0,10))

# --------------- Tab 1: General DDM ---------------
tab1 = tk.Frame(notebook, bg=BG_COLOR)
notebook.add(tab1, text="General DDM")
f1 = tk.Frame(tab1, bg=BG_COLOR); f1.pack(padx=20, pady=10, fill=tk.BOTH, expand=False)
tk.Label(f1, text="Discount Rate (r) [e.g., 0.07 for 7%]", bg=BG_COLOR, fg=FG_COLOR, font=FONT_MEDIUM).grid(row=0, column=0, sticky="w")
e = tk.Entry(f1, width=60, font=FONT_SMALL, bg=ENTRY_BG, fg=FG_COLOR, insertbackground='white', relief="flat")
# No default
e.grid(row=1, column=0, pady=(0,10))
widgets['entry_r_gen'] = e
tk.Label(f1, text="Dividends (one per line, one year each)", bg=BG_COLOR, fg=FG_COLOR, font=FONT_MEDIUM).grid(row=2, column=0, sticky="w")
t = tk.Text(f1, width=70, height=8, font=("Consolas",10), bg=ENTRY_BG, fg=FG_COLOR, relief="flat", padx=5, pady=5)
# No sample text
t.grid(row=3, column=0, pady=(0,10))
widgets['text_dividends'] = t
btn_gen = tk.Button(f1, text="Calculate", command=calculate_ddm_general, bg=ACCENT_COLOR, fg=BG_COLOR, font=("Segoe UI",11,"bold"), relief="flat", cursor="hand2")
btn_gen.grid(row=4, column=0, pady=(5,0))
lbl_result_gen = tk.Label(f1, text="", font=("Segoe UI",13,"bold"), bg=BG_COLOR, fg=GREEN_COLOR)
lbl_result_gen.grid(row=5, column=0, pady=(8,0))
frame_plot_gen = tk.Frame(tab1, bg=BG_COLOR)
frame_plot_gen.pack(fill=tk.BOTH, expand=True, padx=20, pady=(8,12))

# --------------- Tab 2: Gordon ---------------
tab2 = tk.Frame(notebook, bg=BG_COLOR)
notebook.add(tab2, text="Gordon Growth")
f2 = tk.Frame(tab2, bg=BG_COLOR); f2.pack(padx=20, pady=10, fill=tk.BOTH, expand=False)
tk.Label(f2, text="Current Dividend (D0)", bg=BG_COLOR, fg=FG_COLOR, font=FONT_MEDIUM).grid(row=0, column=0, sticky="w")
e = tk.Entry(f2, width=60, font=FONT_SMALL, bg=ENTRY_BG, fg=FG_COLOR, relief="flat"); e.grid(row=1, column=0, pady=(0,8))
widgets['entry_D0'] = e
tk.Label(f2, text="Discount Rate (r)", bg=BG_COLOR, fg=FG_COLOR, font=FONT_MEDIUM).grid(row=2, column=0, sticky="w")
e = tk.Entry(f2, width=60, font=FONT_SMALL, bg=ENTRY_BG, fg=FG_COLOR, relief="flat"); e.grid(row=3, column=0, pady=(0,8))
widgets['entry_r_gord'] = e
tk.Label(f2, text="Growth Rate (g) [e.g., 0.02 for 2%]", bg=BG_COLOR, fg=FG_COLOR, font=FONT_MEDIUM).grid(row=4, column=0, sticky="w")
e = tk.Entry(f2, width=60, font=FONT_SMALL, bg=ENTRY_BG, fg=FG_COLOR, relief="flat"); e.grid(row=5, column=0, pady=(0,12))
widgets['entry_g'] = e
btn_gord = tk.Button(f2, text="Calculate", command=calculate_gordon, bg=ACCENT_COLOR, fg=BG_COLOR, font=("Segoe UI",11,"bold"), relief="flat", cursor="hand2")
btn_gord.grid(row=6, column=0, pady=(5,0))
lbl_result_gord = tk.Label(f2, text="", font=("Segoe UI",13,"bold"), bg=BG_COLOR, fg=GREEN_COLOR)
lbl_result_gord.grid(row=7, column=0, pady=(8,0))
frame_plot_gord = tk.Frame(tab2, bg=BG_COLOR)
frame_plot_gord.pack(fill=tk.BOTH, expand=True, padx=20, pady=(8,12))

# --------------- Tab 3: Growth Estimator ---------------
tab3 = tk.Frame(notebook, bg=BG_COLOR)
notebook.add(tab3, text="Growth Estimator")
f3 = tk.Frame(tab3, bg=BG_COLOR); f3.pack(padx=20, pady=10, fill=tk.BOTH, expand=True)
hframe = tk.LabelFrame(f3, text="Historical Method", bg=BG_COLOR, fg=ACCENT_COLOR, font=FONT_MEDIUM, relief="groove", bd=1)
hframe.pack(fill=tk.X, pady=(0,10))
tk.Label(hframe, text="Past DPS (oldest first) - one per line:", bg=BG_COLOR, fg=FG_COLOR, font=FONT_SMALL).grid(row=0, column=0, sticky="w", padx=5, pady=(5,0))
t = tk.Text(hframe, width=60, height=4, font=("Consolas",10), bg=ENTRY_BG, fg=FG_COLOR, relief="flat")
t.grid(row=1, column=0, padx=5, pady=5)
widgets['text_hist'] = t
btn_hist = tk.Button(hframe, text="Estimate g", command=lambda: use_this_g(historical_g(), 1), bg=ACCENT_COLOR, fg=BG_COLOR, font=("Segoe UI",10,"bold"), relief="flat", cursor="hand2")
btn_hist.grid(row=1, column=1, padx=5)
lbl_hist_result = tk.Label(hframe, text="", bg=BG_COLOR, fg=GREEN_COLOR, font=FONT_SMALL)
lbl_hist_result.grid(row=2, column=0, columnspan=2, pady=(0,5))
sframe = tk.LabelFrame(f3, text="Sustainable Growth", bg=BG_COLOR, fg=ACCENT_COLOR, font=FONT_MEDIUM, relief="groove", bd=1)
sframe.pack(fill=tk.X, pady=(0,10))
tk.Label(sframe, text="ROE (decimal):", bg=BG_COLOR, fg=FG_COLOR, font=FONT_SMALL).grid(row=0, column=0, sticky="w", padx=5, pady=2)
e = tk.Entry(sframe, width=36, font=FONT_SMALL, bg=ENTRY_BG, fg=FG_COLOR, relief="flat"); e.grid(row=0, column=1, padx=5, pady=2)
widgets['entry_roe'] = e
tk.Label(sframe, text="Payout Ratio:", bg=BG_COLOR, fg=FG_COLOR, font=FONT_SMALL).grid(row=1, column=0, sticky="w", padx=5, pady=2)
e = tk.Entry(sframe, width=36, font=FONT_SMALL, bg=ENTRY_BG, fg=FG_COLOR, relief="flat"); e.grid(row=1, column=1, padx=5, pady=2)
widgets['entry_payout'] = e
btn_sus = tk.Button(sframe, text="Estimate g", command=lambda: use_this_g(sustainable_g(), 1), bg=ACCENT_COLOR, fg=BG_COLOR, font=("Segoe UI",10,"bold"), relief="flat", cursor="hand2")
btn_sus.grid(row=0, column=2, rowspan=2, padx=10)
lbl_sus_result = tk.Label(sframe, text="", bg=BG_COLOR, fg=GREEN_COLOR, font=FONT_SMALL)
lbl_sus_result.grid(row=2, column=0, columnspan=3, pady=(0,5))
iframe = tk.LabelFrame(f3, text="Implied Growth", bg=BG_COLOR, fg=ACCENT_COLOR, font=FONT_MEDIUM, relief="groove", bd=1)
iframe.pack(fill=tk.X, pady=(0,10))
tk.Label(iframe, text="Current Price (P0):", bg=BG_COLOR, fg=FG_COLOR, font=FONT_SMALL).grid(row=0, column=0, sticky="w", padx=5, pady=2)
e = tk.Entry(iframe, width=36, font=FONT_SMALL, bg=ENTRY_BG, fg=FG_COLOR, relief="flat"); e.grid(row=0, column=1, padx=5, pady=2)
widgets['entry_price'] = e
tk.Label(iframe, text="Expected Dividend (D1):", bg=BG_COLOR, fg=FG_COLOR, font=FONT_SMALL).grid(row=1, column=0, sticky="w", padx=5, pady=2)
e = tk.Entry(iframe, width=36, font=FONT_SMALL, bg=ENTRY_BG, fg=FG_COLOR, relief="flat"); e.grid(row=1, column=1, padx=5, pady=2)
widgets['entry_D1_implied'] = e
tk.Label(iframe, text="Required Return (r):", bg=BG_COLOR, fg=FG_COLOR, font=FONT_SMALL).grid(row=2, column=0, sticky="w", padx=5, pady=2)
e = tk.Entry(iframe, width=36, font=FONT_SMALL, bg=ENTRY_BG, fg=FG_COLOR, relief="flat"); e.grid(row=2, column=1, padx=5, pady=2)
widgets['entry_r_implied'] = e
btn_impl = tk.Button(iframe, text="Estimate g", command=lambda: use_this_g(implied_g(), 1), bg=ACCENT_COLOR, fg=BG_COLOR, font=("Segoe UI",10,"bold"), relief="flat", cursor="hand2")
btn_impl.grid(row=0, column=2, rowspan=3, padx=10)
lbl_impl_result = tk.Label(iframe, text="", bg=BG_COLOR, fg=GREEN_COLOR, font=FONT_SMALL)
lbl_impl_result.grid(row=3, column=0, columnspan=3, pady=(0,5))

# --------------- Tab 4: Two-Stage DDM ---------------
tab4 = tk.Frame(notebook, bg=BG_COLOR)
notebook.add(tab4, text="Two-Stage DDM")
f4 = tk.Frame(tab4, bg=BG_COLOR); f4.pack(padx=20, pady=10, fill=tk.BOTH, expand=False)
for i, (lbl, key, _) in enumerate([
    ("D0", "entry_D0_2s", ""), ("r", "entry_r_2s", ""), ("g1 (high growth)", "entry_g1", ""),
    ("Years of high growth (n)", "entry_n", ""), ("g2 (perpetual growth)", "entry_g2", "")
]):
    tk.Label(f4, text=lbl, bg=BG_COLOR, fg=FG_COLOR, font=FONT_MEDIUM).grid(row=i*2, column=0, sticky="w", pady=(0,2))
    e = tk.Entry(f4, width=60, font=FONT_SMALL, bg=ENTRY_BG, fg=FG_COLOR, relief="flat")
    e.grid(row=i*2+1, column=0, pady=(0,8))
    widgets[key] = e
btn_2s = tk.Button(f4, text="Calculate", command=calculate_two_stage, bg=ACCENT_COLOR, fg=BG_COLOR, font=("Segoe UI",11,"bold"), relief="flat", cursor="hand2")
btn_2s.grid(row=10, column=0, pady=(5,0))
lbl_result_2s = tk.Label(f4, text="", font=("Segoe UI",13,"bold"), bg=BG_COLOR, fg=GREEN_COLOR)
lbl_result_2s.grid(row=11, column=0, pady=(8,0))
frame_plot_2s = tk.Frame(tab4, bg=BG_COLOR)
frame_plot_2s.pack(fill=tk.BOTH, expand=True, padx=20, pady=(8,12))

# --------------- Tab 5: P/E ---------------
tab5 = tk.Frame(notebook, bg=BG_COLOR)
notebook.add(tab5, text="P/E")
f5 = tk.Frame(tab5, bg=BG_COLOR); f5.pack(padx=20, pady=10, fill=tk.BOTH, expand=False)
tk.Label(f5, text="EPS", bg=BG_COLOR, fg=FG_COLOR, font=FONT_MEDIUM).grid(row=0, column=0, sticky="w", pady=(0,2))
e = tk.Entry(f5, width=60, font=FONT_SMALL, bg=ENTRY_BG, fg=FG_COLOR, relief="flat"); e.grid(row=1, column=0, pady=(0,12))
widgets['entry_eps'] = e
pe_method = tk.IntVar(value=1)
tk.Radiobutton(f5, text="Relative Method", variable=pe_method, value=1, bg=BG_COLOR, fg=FG_COLOR, font=FONT_SMALL, selectcolor=ENTRY_BG).grid(row=2, column=0, sticky="w")
tk.Radiobutton(f5, text="Fundamental Method", variable=pe_method, value=2, bg=BG_COLOR, fg=FG_COLOR, font=FONT_SMALL, selectcolor=ENTRY_BG).grid(row=3, column=0, sticky="w", pady=(0,10))
frame_rel = tk.LabelFrame(f5, text="Relative Inputs", bg=BG_COLOR, fg=ACCENT_COLOR, font=FONT_SMALL, relief="groove")
frame_rel.grid(row=4, column=0, sticky="ew", pady=(0,10))
tk.Label(frame_rel, text="Peer P/E multiples (one per line):", bg=BG_COLOR, fg=FG_COLOR, font=FONT_SMALL).pack(anchor="w", padx=5, pady=(5,0))
t = tk.Text(frame_rel, width=60, height=4, font=("Consolas",10), bg=ENTRY_BG, fg=FG_COLOR, relief="flat")
t.pack(padx=5, pady=5)
widgets['text_pe_peers'] = t
frame_just = tk.LabelFrame(f5, text="Fundamental Inputs", bg=BG_COLOR, fg=ACCENT_COLOR, font=FONT_SMALL, relief="groove")
frame_just.grid(row=5, column=0, sticky="ew", pady=(0,10))
for i, (lbl, key) in enumerate([("Payout Ratio", "entry_payout_pe"), ("r", "entry_r_pe"), ("g", "entry_g_pe")]):
    tk.Label(frame_just, text=lbl, bg=BG_COLOR, fg=FG_COLOR, font=FONT_SMALL).grid(row=i, column=0, sticky="w", padx=5, pady=2)
    e = tk.Entry(frame_just, width=36, font=FONT_SMALL, bg=ENTRY_BG, fg=FG_COLOR, relief="flat")
    e.grid(row=i, column=1, padx=5, pady=2)
    widgets[key] = e
btn_pe = tk.Button(f5, text="Calculate", command=calculate_pe, bg=ACCENT_COLOR, fg=BG_COLOR, font=("Segoe UI",11,"bold"), relief="flat", cursor="hand2")
btn_pe.grid(row=6, column=0, pady=(10,5))
lbl_pe_result = tk.Label(f5, text="", font=("Segoe UI",13,"bold"), bg=BG_COLOR, fg=GREEN_COLOR)
lbl_pe_result.grid(row=7, column=0, pady=(8,0))
tk.Frame(tab5, bg=BG_COLOR).pack(fill=tk.BOTH, expand=True)

# --------------- Tab 6: P/S ---------------
tab6 = tk.Frame(notebook, bg=BG_COLOR)
notebook.add(tab6, text="P/S")
f6 = tk.Frame(tab6, bg=BG_COLOR); f6.pack(padx=20, pady=10, fill=tk.BOTH, expand=False)
tk.Label(f6, text="Sales per Share (S)", bg=BG_COLOR, fg=FG_COLOR, font=FONT_MEDIUM).grid(row=0, column=0, sticky="w", pady=(0,2))
e = tk.Entry(f6, width=60, font=FONT_SMALL, bg=ENTRY_BG, fg=FG_COLOR, relief="flat"); e.grid(row=1, column=0, pady=(0,12))
widgets['entry_sales'] = e
ps_method = tk.IntVar(value=1)
tk.Radiobutton(f6, text="Relative Method", variable=ps_method, value=1, bg=BG_COLOR, fg=FG_COLOR, font=FONT_SMALL, selectcolor=ENTRY_BG).grid(row=2, column=0, sticky="w")
tk.Radiobutton(f6, text="Fundamental Method", variable=ps_method, value=2, bg=BG_COLOR, fg=FG_COLOR, font=FONT_SMALL, selectcolor=ENTRY_BG).grid(row=3, column=0, sticky="w", pady=(0,10))
frame_rel_ps = tk.LabelFrame(f6, text="Relative Inputs", bg=BG_COLOR, fg=ACCENT_COLOR, font=FONT_SMALL, relief="groove")
frame_rel_ps.grid(row=4, column=0, sticky="ew", pady=(0,10))
tk.Label(frame_rel_ps, text="Peer P/S multiples:", bg=BG_COLOR, fg=FG_COLOR, font=FONT_SMALL).pack(anchor="w", padx=5, pady=(5,0))
t = tk.Text(frame_rel_ps, width=60, height=4, font=("Consolas",10), bg=ENTRY_BG, fg=FG_COLOR, relief="flat")
t.pack(padx=5, pady=5)
widgets['text_ps_peers'] = t
frame_just_ps = tk.LabelFrame(f6, text="Fundamental Inputs", bg=BG_COLOR, fg=ACCENT_COLOR, font=FONT_SMALL, relief="groove")
frame_just_ps.grid(row=5, column=0, sticky="ew", pady=(0,10))
for i, (lbl, key) in enumerate([("Net Profit Margin", "entry_ps_margin"), ("Payout Ratio", "entry_payout_ps"), ("r", "entry_r_ps"), ("g", "entry_g_ps")]):
    tk.Label(frame_just_ps, text=lbl, bg=BG_COLOR, fg=FG_COLOR, font=FONT_SMALL).grid(row=i, column=0, sticky="w", padx=5, pady=2)
    e = tk.Entry(frame_just_ps, width=36, font=FONT_SMALL, bg=ENTRY_BG, fg=FG_COLOR, relief="flat")
    e.grid(row=i, column=1, padx=5, pady=2)
    widgets[key] = e
btn_ps = tk.Button(f6, text="Calculate", command=calculate_ps, bg=ACCENT_COLOR, fg=BG_COLOR, font=("Segoe UI",11,"bold"), relief="flat", cursor="hand2")
btn_ps.grid(row=6, column=0, pady=(10,5))
lbl_ps_result = tk.Label(f6, text="", font=("Segoe UI",13,"bold"), bg=BG_COLOR, fg=GREEN_COLOR)
lbl_ps_result.grid(row=7, column=0, pady=(8,0))
tk.Frame(tab6, bg=BG_COLOR).pack(fill=tk.BOTH, expand=True)

# --------------- Tab 7: P/B ---------------
tab7 = tk.Frame(notebook, bg=BG_COLOR)
notebook.add(tab7, text="P/B")
f7 = tk.Frame(tab7, bg=BG_COLOR); f7.pack(padx=20, pady=10, fill=tk.BOTH, expand=False)
tk.Label(f7, text="Book Value per Share (BVPS)", bg=BG_COLOR, fg=FG_COLOR, font=FONT_MEDIUM).grid(row=0, column=0, sticky="w", pady=(0,2))
e = tk.Entry(f7, width=60, font=FONT_SMALL, bg=ENTRY_BG, fg=FG_COLOR, relief="flat"); e.grid(row=1, column=0, pady=(0,12))
widgets['entry_bvps'] = e
pb_method = tk.IntVar(value=1)
tk.Radiobutton(f7, text="Relative Method", variable=pb_method, value=1, bg=BG_COLOR, fg=FG_COLOR, font=FONT_SMALL, selectcolor=ENTRY_BG).grid(row=2, column=0, sticky="w")
tk.Radiobutton(f7, text="Fundamental Method", variable=pb_method, value=2, bg=BG_COLOR, fg=FG_COLOR, font=FONT_SMALL, selectcolor=ENTRY_BG).grid(row=3, column=0, sticky="w", pady=(0,10))
frame_rel_pb = tk.LabelFrame(f7, text="Relative Inputs", bg=BG_COLOR, fg=ACCENT_COLOR, font=FONT_SMALL, relief="groove")
frame_rel_pb.grid(row=4, column=0, sticky="ew", pady=(0,10))
tk.Label(frame_rel_pb, text="Peer P/B multiples:", bg=BG_COLOR, fg=FG_COLOR, font=FONT_SMALL).pack(anchor="w", padx=5, pady=(5,0))
t = tk.Text(frame_rel_pb, width=60, height=4, font=("Consolas",10), bg=ENTRY_BG, fg=FG_COLOR, relief="flat")
t.pack(padx=5, pady=5)
widgets['text_pb_peers'] = t
frame_just_pb = tk.LabelFrame(f7, text="Fundamental Inputs", bg=BG_COLOR, fg=ACCENT_COLOR, font=FONT_SMALL, relief="groove")
frame_just_pb.grid(row=5, column=0, sticky="ew", pady=(0,10))
for i, (lbl, key) in enumerate([("ROE", "entry_roe_pb"), ("r", "entry_r_pb"), ("g", "entry_g_pb")]):
    tk.Label(frame_just_pb, text=lbl, bg=BG_COLOR, fg=FG_COLOR, font=FONT_SMALL).grid(row=i, column=0, sticky="w", padx=5, pady=2)
    e = tk.Entry(frame_just_pb, width=36, font=FONT_SMALL, bg=ENTRY_BG, fg=FG_COLOR, relief="flat")
    e.grid(row=i, column=1, padx=5, pady=2)
    widgets[key] = e
btn_pb = tk.Button(f7, text="Calculate", command=calculate_pb, bg=ACCENT_COLOR, fg=BG_COLOR, font=("Segoe UI",11,"bold"), relief="flat", cursor="hand2")
btn_pb.grid(row=6, column=0, pady=(10,5))
lbl_pb_result = tk.Label(f7, text="", font=("Segoe UI",13,"bold"), bg=BG_COLOR, fg=GREEN_COLOR)
lbl_pb_result.grid(row=7, column=0, pady=(8,0))
tk.Frame(tab7, bg=BG_COLOR).pack(fill=tk.BOTH, expand=True)

# --------------- Tab 8: P/CF ---------------
tab8 = tk.Frame(notebook, bg=BG_COLOR)
notebook.add(tab8, text="P/CF")
f8 = tk.Frame(tab8, bg=BG_COLOR); f8.pack(padx=20, pady=10, fill=tk.BOTH, expand=False)
tk.Label(f8, text="Cash Flow per Share (CF)", bg=BG_COLOR, fg=FG_COLOR, font=FONT_MEDIUM).grid(row=0, column=0, sticky="w", pady=(0,2))
e = tk.Entry(f8, width=60, font=FONT_SMALL, bg=ENTRY_BG, fg=FG_COLOR, relief="flat"); e.grid(row=1, column=0, pady=(0,12))
widgets['entry_cf'] = e
pcf_method = tk.IntVar(value=1)
tk.Radiobutton(f8, text="Relative Method", variable=pcf_method, value=1, bg=BG_COLOR, fg=FG_COLOR, font=FONT_SMALL, selectcolor=ENTRY_BG).grid(row=2, column=0, sticky="w")
tk.Radiobutton(f8, text="Fundamental Method", variable=pcf_method, value=2, bg=BG_COLOR, fg=FG_COLOR, font=FONT_SMALL, selectcolor=ENTRY_BG).grid(row=3, column=0, sticky="w", pady=(0,10))
frame_rel_pcf = tk.LabelFrame(f8, text="Relative Inputs", bg=BG_COLOR, fg=ACCENT_COLOR, font=FONT_SMALL, relief="groove")
frame_rel_pcf.grid(row=4, column=0, sticky="ew", pady=(0,10))
tk.Label(frame_rel_pcf, text="Peer P/CF multiples:", bg=BG_COLOR, fg=FG_COLOR, font=FONT_SMALL).pack(anchor="w", padx=5, pady=(5,0))
t = tk.Text(frame_rel_pcf, width=60, height=4, font=("Consolas",10), bg=ENTRY_BG, fg=FG_COLOR, relief="flat")
t.pack(padx=5, pady=5)
widgets['text_pcf_peers'] = t
frame_just_pcf = tk.LabelFrame(f8, text="Fundamental Inputs", bg=BG_COLOR, fg=ACCENT_COLOR, font=FONT_SMALL, relief="groove")
frame_just_pcf.grid(row=5, column=0, sticky="ew", pady=(0,10))
for i, (lbl, key) in enumerate([("Payout Ratio (D/CF)", "entry_payout_cf"), ("r", "entry_r_cf"), ("g", "entry_g_cf")]):
    tk.Label(frame_just_pcf, text=lbl, bg=BG_COLOR, fg=FG_COLOR, font=FONT_SMALL).grid(row=i, column=0, sticky="w", padx=5, pady=2)
    e = tk.Entry(frame_just_pcf, width=36, font=FONT_SMALL, bg=ENTRY_BG, fg=FG_COLOR, relief="flat")
    e.grid(row=i, column=1, padx=5, pady=2)
    widgets[key] = e
btn_pcf = tk.Button(f8, text="Calculate", command=calculate_pcf, bg=ACCENT_COLOR, fg=BG_COLOR, font=("Segoe UI",11,"bold"), relief="flat", cursor="hand2")
btn_pcf.grid(row=6, column=0, pady=(10,5))
lbl_pcf_result = tk.Label(f8, text="", font=("Segoe UI",13,"bold"), bg=BG_COLOR, fg=GREEN_COLOR)
lbl_pcf_result.grid(row=7, column=0, pady=(8,0))
tk.Frame(tab8, bg=BG_COLOR).pack(fill=tk.BOTH, expand=True)

# --------------- Tab 9: Financial Ratios ---------------
tab9 = tk.Frame(notebook, bg=BG_COLOR)
notebook.add(tab9, text="Financial Ratios")
f9 = tk.Frame(tab9, bg=BG_COLOR); f9.pack(padx=20, pady=10, fill=tk.BOTH, expand=True)
tk.Label(f9, text="Calculate financial ratios from raw data", bg=BG_COLOR, fg=ACCENT_COLOR, font=FONT_MEDIUM).grid(row=0, column=0, columnspan=2, pady=(0,10))
for i, (lbl, key) in enumerate([("Net Income", "entry_ni"), ("Revenue", "entry_rev"), ("Assets", "entry_assets"), ("Equity", "entry_equity"), ("Debt", "entry_debt"), ("Shares Outstanding", "entry_shares")], start=1):
    tk.Label(f9, text=lbl+":", bg=BG_COLOR, fg=FG_COLOR, font=FONT_SMALL).grid(row=i, column=0, sticky="w", padx=5, pady=2)
    e = tk.Entry(f9, width=45, font=FONT_SMALL, bg=ENTRY_BG, fg=FG_COLOR, relief="flat")
    e.grid(row=i, column=1, padx=5, pady=2)
    widgets[key] = e
btn_ratios = tk.Button(f9, text="Calculate Ratios", command=calculate_ratios, bg=ACCENT_COLOR, fg=BG_COLOR, font=("Segoe UI",11,"bold"))
btn_ratios.grid(row=7, column=0, columnspan=2, pady=10)
results_frame = tk.Frame(f9, bg=BG_COLOR)
results_frame.grid(row=8, column=0, columnspan=2, sticky="ew")
tk.Label(results_frame, text="EPS:", bg=BG_COLOR, fg=FG_COLOR).grid(row=0, column=0, sticky="w", padx=5)
lbl_eps = tk.Label(results_frame, text="", bg=BG_COLOR, fg=GREEN_COLOR); lbl_eps.grid(row=0, column=1, sticky="w")
tk.Label(results_frame, text="ROE:", bg=BG_COLOR, fg=FG_COLOR).grid(row=1, column=0, sticky="w", padx=5)
lbl_roe = tk.Label(results_frame, text="", bg=BG_COLOR, fg=GREEN_COLOR); lbl_roe.grid(row=1, column=1, sticky="w")
tk.Label(results_frame, text="ROA:", bg=BG_COLOR, fg=FG_COLOR).grid(row=2, column=0, sticky="w", padx=5)
lbl_roa = tk.Label(results_frame, text="", bg=BG_COLOR, fg=GREEN_COLOR); lbl_roa.grid(row=2, column=1, sticky="w")
tk.Label(results_frame, text="Net Margin:", bg=BG_COLOR, fg=FG_COLOR).grid(row=3, column=0, sticky="w", padx=5)
lbl_margin = tk.Label(results_frame, text="", bg=BG_COLOR, fg=GREEN_COLOR); lbl_margin.grid(row=3, column=1, sticky="w")
tk.Label(results_frame, text="Debt/Equity:", bg=BG_COLOR, fg=FG_COLOR).grid(row=4, column=0, sticky="w", padx=5)
lbl_de = tk.Label(results_frame, text="", bg=BG_COLOR, fg=GREEN_COLOR); lbl_de.grid(row=4, column=1, sticky="w")
tk.Label(results_frame, text="BVPS:", bg=BG_COLOR, fg=FG_COLOR).grid(row=5, column=0, sticky="w", padx=5)
lbl_bvps = tk.Label(results_frame, text="", bg=BG_COLOR, fg=GREEN_COLOR); lbl_bvps.grid(row=5, column=1, sticky="w")
frame_gauge = tk.Frame(f9, bg=BG_COLOR)
frame_gauge.grid(row=9, column=0, columnspan=2, pady=5)
lbl_health_status = tk.Label(f9, text="", bg=BG_COLOR, font=("Segoe UI", 12, "bold"))
lbl_health_status.grid(row=10, column=0, columnspan=2, pady=5)
lbl_interpret = tk.Label(f9, text="", bg=BG_COLOR, fg=YELLOW_COLOR, font=FONT_MEDIUM)
lbl_interpret.grid(row=11, column=0, columnspan=2, pady=5)
guide = """Guidelines:
ROE > 15% Good, 10%-15% Average, < 10% Weak
Debt/Equity < 1 Safe, 1-2 Moderate, > 2 Risky
P/E: < 10 Undervalued, 10-20 Fair, > 20 Expensive (industry dependent)
P/B: < 1 Possibly undervalued, > 3 Expensive
"""
tk.Label(f9, text=guide, bg=BG_COLOR, fg=FG_COLOR, font=("Segoe UI", 9), justify="left").grid(row=12, column=0, columnspan=2, pady=(10,0))

# --------------- Tab 10: Decision Dashboard ---------------
tab10 = tk.Frame(notebook, bg=BG_COLOR)
notebook.add(tab10, text="Decision Dashboard")
f10 = tk.Frame(tab10, bg=BG_COLOR); f10.pack(padx=20, pady=10, fill=tk.BOTH, expand=True)

model_vars = {model: tk.BooleanVar(value=False) for model in VALUATION_MODELS}

tk.Label(f10, text="Select valuation models for consensus:", bg=BG_COLOR, fg=ACCENT_COLOR, font=FONT_MEDIUM).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0,10))
chk_frame = tk.Frame(f10, bg=BG_COLOR)
chk_frame.grid(row=1, column=0, columnspan=2, sticky="w")
for i, model in enumerate(VALUATION_MODELS):
    tk.Checkbutton(chk_frame, text=model, variable=model_vars[model],
                   bg=BG_COLOR, fg=FG_COLOR, selectcolor=ENTRY_BG, font=FONT_SMALL,
                   activebackground=BG_COLOR, activeforeground=FG_COLOR).grid(row=i//4, column=i%4, sticky="w", padx=5, pady=2)

tk.Label(f10, text="Current Market Price:", bg=BG_COLOR, fg=FG_COLOR, font=FONT_MEDIUM).grid(row=2, column=0, sticky="w", padx=5, pady=(15,5))
e = tk.Entry(f10, width=45, font=FONT_SMALL, bg=ENTRY_BG, fg=FG_COLOR, relief="flat"); e.grid(row=2, column=1, padx=5, pady=(15,5), sticky="w")
widgets['entry_market_price'] = e

tk.Label(f10, text="Confidence Threshold (%):", bg=BG_COLOR, fg=FG_COLOR, font=FONT_SMALL).grid(row=3, column=0, sticky="w", padx=5, pady=5)
e = tk.Entry(f10, width=24, font=FONT_SMALL, bg=ENTRY_BG, fg=FG_COLOR, relief="flat"); e.grid(row=3, column=1, padx=5, pady=5, sticky="w")
widgets['entry_threshold'] = e
tk.Label(f10, text="(Margin of Safety: required % difference to trigger Buy/Sell)",
         bg=BG_COLOR, fg=FG_COLOR, font=("Segoe UI", 8)).grid(row=4, column=0, columnspan=2, sticky="w", padx=5)

btn_analyze = tk.Button(f10, text="Analyze & Decide", command=analyze_decision,
                        bg=ACCENT_COLOR, fg=BG_COLOR, font=("Segoe UI",12,"bold"), relief="flat", cursor="hand2")
btn_analyze.grid(row=5, column=0, columnspan=2, pady=15)

lbl_verdict = tk.Label(f10, text="", font=("Segoe UI", 16, "bold"), bg=BG_COLOR)
lbl_verdict.grid(row=6, column=0, columnspan=2)

frame_decision = tk.Frame(f10, bg=BG_COLOR)
frame_decision.grid(row=7, column=0, columnspan=2, sticky="nsew", pady=10)
f10.grid_rowconfigure(7, weight=1)

root.mainloop()