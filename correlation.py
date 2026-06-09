import tkinter as tk
from tkinter import ttk
import customtkinter as ctk
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from scipy import stats
from scipy.stats import t
from sklearn.metrics import r2_score
from sklearn.linear_model import LinearRegression
from sklearn.preprocessing import PolynomialFeatures

class CorrelationAnalysisWindow(ctk.CTkToplevel):
    def __init__(self, x_names, y_names, year, model_type, organizations, x_values_dict, y_values_dict):
        super().__init__()
        self.title("Результаты корреляционно-регрессионного анализа")
        self.x_names = x_names
        self.y_names = y_names
        self.year = year
        self.model_type = model_type
        self.organizations = organizations
        self.x_values_dict = x_values_dict
        self.y_values_dict = y_values_dict

        self.is_multiple = len(x_names) > 1
        self.is_pair = len(x_names) == 1 and len(y_names) >= 1

        window_width = 1400 if self.is_multiple else 1200
        window_height = 800
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        center_x = int(screen_width / 2 - window_width / 2)
        center_y = int(screen_height / 2 - window_height / 2)
        self.geometry(f'{window_width}x{window_height}+{center_x}+{center_y}')
        self.after(100, self.focus)

        self.results = {}
        self.regression_models = {}   # для прогноза

        # Встроенные холсты matplotlib (для очистки при закрытии)
        self._canvases = []
        self.protocol("WM_DELETE_WINDOW", self.close_window)

        self.create_widgets()
        self.perform_analysis()

    def close_window(self):
        """Корректно освобождает встроенные холсты matplotlib и закрывает окно."""
        for canvas in self._canvases:
            try:
                fig = canvas.figure
                canvas.get_tk_widget().destroy()
                plt.close(fig)
            except Exception:
                pass
        self._canvases.clear()
        try:
            self.grab_release()
        except Exception:
            pass
        self.destroy()

    # -------------------- Интерфейс --------------------
    def create_widgets(self):
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        self.results_frame = ctk.CTkFrame(self.notebook, fg_color="white")
        self.notebook.add(self.results_frame, text="📊 Результаты анализа")

        self.plots_frame = ctk.CTkFrame(self.notebook, fg_color="white")
        self.notebook.add(self.plots_frame, text="📈 Графики")
        self.plots_container = ctk.CTkScrollableFrame(self.plots_frame, fg_color="white")
        self.plots_container.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        self.data_frame = ctk.CTkFrame(self.notebook, fg_color="white")
        self.notebook.add(self.data_frame, text="📋 Исходные данные")

        # Вкладка прогноза
        self.pred_frame = ctk.CTkFrame(self.notebook, fg_color="white")
        self.notebook.add(self.pred_frame, text="🔮 Прогноз")
        self.create_prediction_widgets()

        self.results_text_frame = ctk.CTkScrollableFrame(self.results_frame, fg_color="white")
        self.results_text_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        self.results_label = ctk.CTkLabel(
            self.results_text_frame, text="", font=ctk.CTkFont(size=12),
            justify=tk.LEFT, wraplength=1100
        )
        self.results_label.pack(anchor=tk.NW, padx=10, pady=10)

        self.create_data_table()

    def create_data_table(self):
        table_frame = ctk.CTkFrame(self.data_frame, fg_color="white")
        table_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        columns = ["Организация"] + self.x_names + self.y_names
        self.tree = ttk.Treeview(table_frame, columns=columns, show='headings', height=20)
        for col in columns:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=150, anchor=tk.CENTER)
        vsb = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        hsb = ttk.Scrollbar(table_frame, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")
        table_frame.grid_rowconfigure(0, weight=1)
        table_frame.grid_columnconfigure(0, weight=1)

    def fill_data_table(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        for i, org in enumerate(self.organizations):
            row = [org]
            for x_name in self.x_names:
                row.append(self.x_values_dict[x_name][i])
            for y_name in self.y_names:
                row.append(self.y_values_dict[y_name][i])
            self.tree.insert('', tk.END, values=row)

    # -------------------- Прогноз --------------------
    def create_prediction_widgets(self):
        top_frame = ctk.CTkFrame(self.pred_frame, fg_color="white")
        top_frame.pack(fill=tk.X, padx=20, pady=10)
        ctk.CTkLabel(top_frame, text="Зависимая переменная (Y):").pack(side=tk.LEFT, padx=5)
        self.pred_y_combo = ctk.CTkComboBox(top_frame, values=self.y_names, state="readonly", width=200)
        self.pred_y_combo.pack(side=tk.LEFT, padx=5)
        if self.y_names:
            self.pred_y_combo.set(self.y_names[0])

        input_frame = ctk.CTkFrame(self.pred_frame, fg_color="white")
        input_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
        self.x_entries = {}
        for x_name in self.x_names:
            row = ctk.CTkFrame(input_frame, fg_color="white")
            row.pack(fill=tk.X, pady=5)
            ctk.CTkLabel(row, text=f"{x_name}:", width=150).pack(side=tk.LEFT, padx=5)
            ent = ctk.CTkEntry(row, width=200)
            ent.pack(side=tk.LEFT, padx=5)
            self.x_entries[x_name] = ent

        self.pred_button = ctk.CTkButton(self.pred_frame, text="Рассчитать прогноз", command=self.calculate_prediction)
        self.pred_button.pack(pady=10)

        self.pred_output = ctk.CTkTextbox(self.pred_frame, height=200, width=600)
        self.pred_output.pack(padx=20, pady=10, fill=tk.BOTH, expand=True)

    def calculate_prediction(self):
        y_name = self.pred_y_combo.get()
        if not y_name:
            self.pred_output.delete("1.0", tk.END)
            self.pred_output.insert(tk.END, "Выберите Y")
            return

        x_vals = []
        for x_name in self.x_names:
            val_str = self.x_entries[x_name].get()
            if not val_str:
                self.pred_output.delete("1.0", tk.END)
                self.pred_output.insert(tk.END, f"Введите значение для {x_name}")
                return
            try:
                val = float(val_str)
            except:
                self.pred_output.delete("1.0", tk.END)
                self.pred_output.insert(tk.END, f"Некорректное число для {x_name}")
                return
            x_vals.append(val)

        model_info = self.regression_models.get(y_name)
        if not model_info:
            self.pred_output.delete("1.0", tk.END)
            self.pred_output.insert(tk.END, f"Модель для {y_name} не найдена. Сначала выполните анализ.")
            return

        if self.is_pair:
            model_type = model_info['model_type']
            x_pred = x_vals[0]
            if model_type == "Линейная":
                slope = model_info['slope']
                intercept = model_info['intercept']
                y_pred = slope * x_pred + intercept
                n = model_info['n']
                mean_x = model_info['mean_x']
                ssx = model_info['ssx']
                mse = model_info['mse']
                t_val = t.ppf(0.975, df=n-2)
                se_mean = np.sqrt(mse * (1/n + (x_pred - mean_x)**2 / ssx))
                ci_lower = y_pred - t_val * se_mean
                ci_upper = y_pred + t_val * se_mean
                se_pred = np.sqrt(mse * (1 + 1/n + (x_pred - mean_x)**2 / ssx))
                pi_lower = y_pred - t_val * se_pred
                pi_upper = y_pred + t_val * se_pred
                out = f"Прогноз Y для X = {x_pred:.4f}:\n"
                out += f"  Ŷ = {y_pred:.4f}\n"
                out += f"95% доверительный интервал для среднего: [{ci_lower:.4f}; {ci_upper:.4f}]\n"
                out += f"95% интервал предсказания: [{pi_lower:.4f}; {pi_upper:.4f}]"
            elif model_type == "Степенная":
                a = model_info['a']; b = model_info['b']
                y_pred = a * (x_pred ** b)
                out = f"Прогноз Y для X = {x_pred:.4f}:\n  Ŷ = {y_pred:.4f}\n(Доверительный интервал не рассчитывается для степенной модели)"
            elif model_type == "Экспоненциальная":
                a = model_info['a']; b = model_info['b']
                y_pred = a * np.exp(b * x_pred)
                out = f"Прогноз Y для X = {x_pred:.4f}:\n  Ŷ = {y_pred:.4f}\n(Доверительный интервал не рассчитывается для экспоненциальной модели)"
            elif model_type == "Полиномиальная":
                a = model_info['a']; b = model_info['b']; c = model_info['c']
                y_pred = a + b*x_pred + c*(x_pred**2)
                out = f"Прогноз Y для X = {x_pred:.4f}:\n  Ŷ = {y_pred:.4f}\n(Доверительный интервал не рассчитывается для полиномиальной модели)"
            else:
                out = "Неподдерживаемый тип модели"
        else:
            model_type = model_info['model_type']
            if model_type == "Линейная":
                model = model_info['model']
                X_pred = np.array(x_vals).reshape(1, -1)
                if model_info.get('poly_features') is not None:
                    poly = PolynomialFeatures(degree=2, include_bias=False)
                    X_pred = poly.fit_transform(X_pred)
                y_pred = model.predict(X_pred)[0]
                out = f"Прогноз Y = {y_pred:.4f}\n(Доверительный интервал для множественной регрессии не рассчитывается)"
            else:
                out = "Прогноз для нелинейной множественной регрессии не поддерживается"
        self.pred_output.delete("1.0", tk.END)
        self.pred_output.insert(tk.END, out)

    # -------------------- Парная регрессия --------------------
    def perform_pair_regression(self, x_name, y_name, x_values, y_values):
        x = np.array(x_values)
        y = np.array(y_values)
        results = {
            'x_name': x_name, 'y_name': y_name,
            'x': x.tolist(), 'y': y.tolist(),
            'model_type': self.model_type,
            'equation': '', 'r_squared': 0, 'correlation': 0, 'p_value': 0, 'predictions': []
        }
        if self.model_type == "Линейная":
            slope, intercept, r_value, p_value, std_err = stats.linregress(x, y)
            results['slope'], results['intercept'] = slope, intercept
            results['equation'] = f"Y = {slope:.4f} * X + {intercept:.4f}"
            results['r_squared'] = r_value ** 2
            results['correlation'] = r_value
            results['p_value'] = p_value
            results['predictions'] = slope * x + intercept
        elif self.model_type == "Степенная":
            mask = (x > 0) & (y > 0)
            if not np.all(mask):
                return self.perform_pair_regression(x_name, y_name, x_values, y_values)
            log_x, log_y = np.log(x[mask]), np.log(y[mask])
            slope, intercept, r_value, p_value, std_err = stats.linregress(log_x, log_y)
            a, b = np.exp(intercept), slope
            results['a'], results['b'] = a, b
            results['equation'] = f"Y = {a:.4f} * X^{b:.4f}"
            results['r_squared'] = r_value ** 2
            results['correlation'] = r_value
            results['p_value'] = p_value
            results['predictions'] = a * (x ** b)
        elif self.model_type == "Полиномиальная":
            coeffs = np.polyfit(x, y, 2)
            a, b, c = coeffs[2], coeffs[1], coeffs[0]
            results['a'], results['b'], results['c'] = a, b, c
            results['equation'] = f"Y = {c:.4f} * X² + {b:.4f} * X + {a:.4f}"
            results['predictions'] = c * (x ** 2) + b * x + a
            results['r_squared'] = r2_score(y, results['predictions'])
            results['correlation'] = np.corrcoef(y, results['predictions'])[0, 1]
            results['p_value'] = None
        elif self.model_type == "Экспоненциальная":
            mask = y > 0
            if not np.all(mask):
                return self.perform_pair_regression(x_name, y_name, x_values, y_values)
            log_y = np.log(y[mask])
            slope, intercept, r_value, p_value, std_err = stats.linregress(x[mask], log_y)
            a, b = np.exp(intercept), slope
            results['a'], results['b'] = a, b
            results['equation'] = f"Y = {a:.4f} * e^({b:.4f} * X)"
            results['r_squared'] = r_value ** 2
            results['correlation'] = r_value
            results['p_value'] = p_value
            results['predictions'] = a * np.exp(b * x)
        return results

    def create_pair_plot(self, y_name, results):
        fig = Figure(figsize=(8, 6), facecolor='white')
        ax = fig.add_subplot(111)
        ax.set_facecolor('white')
        x = np.array(results['x'])
        y = np.array(results['y'])
        pred = np.array(results['predictions'])
        sorted_idx = np.argsort(x)
        ax.scatter(x, y, color='#4CAF50', s=80, alpha=0.7, label='Фактические данные', zorder=5)
        ax.plot(x[sorted_idx], pred[sorted_idx], color='#FF6B6B', linewidth=2.5,
                label=f'Регрессия: {results["equation"]}', zorder=10)
        ax.set_xlabel(results['x_name'], fontsize=12, fontweight='bold')
        ax.set_ylabel(y_name, fontsize=12, fontweight='bold')
        ax.set_title(f'Зависимость {y_name} от {results["x_name"]}\nR² = {results["r_squared"]:.4f}, r = {results["correlation"]:.4f}',
                     fontsize=14, fontweight='bold', pad=15)
        ax.grid(True, alpha=0.3, linestyle='--')
        ax.legend(loc='best', fontsize=10)
        fig.tight_layout()
        canvas = FigureCanvasTkAgg(fig, self.plots_container)
        canvas.draw()
        canvas.get_tk_widget().pack(pady=10, padx=10, fill=tk.BOTH, expand=True)
        self._canvases.append(canvas)

    # -------------------- Множественная регрессия --------------------
    def perform_multiple_regression(self, y_name, model_type):
        X_raw = np.column_stack([self.x_values_dict[x_name] for x_name in self.x_names])
        y_raw = np.array(self.y_values_dict[y_name])

        if model_type == "Линейная":
            X = X_raw; y = y_raw; transform_y = False
        elif model_type == "Степенная":
            mask = (y_raw > 0) & np.all(X_raw > 0, axis=1)
            if not np.any(mask): return None
            X = np.log(X_raw[mask]); y = np.log(y_raw[mask]); transform_y = True
        elif model_type == "Экспоненциальная":
            mask = y_raw > 0
            if not np.any(mask): return None
            X = X_raw[mask]; y = np.log(y_raw[mask]); transform_y = True
        elif model_type == "Полиномиальная":
            poly = PolynomialFeatures(degree=2, include_bias=False)
            X = poly.fit_transform(X_raw); y = y_raw; transform_y = False
            poly_features = []
            for i, name in enumerate(self.x_names):
                poly_features.append(name)
            for i in range(len(self.x_names)):
                for j in range(i, len(self.x_names)):
                    if i == j: poly_features.append(f"{self.x_names[i]}²")
                    else: poly_features.append(f"{self.x_names[i]}·{self.x_names[j]}")
            self._poly_features = poly_features
        else:
            return None

        mask_final = ~(np.isnan(y) | np.isnan(X).any(axis=1))
        X_clean = X[mask_final]; y_clean = y[mask_final]
        if len(X_clean) < X_clean.shape[1] + 1:
            return None

        model = LinearRegression()
        model.fit(X_clean, y_clean)
        predictions = model.predict(X_clean)

        if transform_y:
            y_true_orig = np.exp(y_clean) if model_type == "Экспоненциальная" else np.exp(y_clean)
            pred_orig = np.exp(predictions)
            r2 = r2_score(y_true_orig, pred_orig)
            corr = np.corrcoef(y_true_orig, pred_orig)[0, 1]
        else:
            y_true_orig = y_clean
            pred_orig = predictions
            r2 = r2_score(y_true_orig, pred_orig)
            corr = np.corrcoef(y_true_orig, pred_orig)[0, 1]

        if model_type == "Полиномиальная":
            coef_names = self._poly_features
        else:
            coef_names = self.x_names

        coeff_dict = {}
        for i, name in enumerate(coef_names):
            coeff_dict[name] = model.coef_[i]

        # Уравнение
        if model_type == "Линейная":
            eq_parts = [f"{model.intercept_:.4f}"]
            for i, name in enumerate(self.x_names):
                coef = model.coef_[i]
                sign = "+" if coef >= 0 else "-"
                eq_parts.append(f" {sign} {abs(coef):.4f} * {name}")
            equation = "Y = " + "".join(eq_parts)
        elif model_type == "Степенная":
            a = np.exp(model.intercept_)
            eq_parts = [f"{a:.4f}"]
            for i, name in enumerate(self.x_names):
                coef = model.coef_[i]
                eq_parts.append(f" * {name}^{coef:.4f}")
            equation = "Y = " + "".join(eq_parts)
        elif model_type == "Экспоненциальная":
            a = np.exp(model.intercept_)
            sum_exp = " + ".join([f"{model.coef_[i]:.4f}*{name}" for i, name in enumerate(self.x_names)])
            equation = f"Y = {a:.4f} * exp( {sum_exp} )"
        elif model_type == "Полиномиальная":
            eq_parts = [f"{model.intercept_:.4f}"]
            for i, name in enumerate(coef_names):
                coef = model.coef_[i]
                if abs(coef) < 1e-8: continue
                sign = "+" if coef >= 0 else "-"
                eq_parts.append(f" {sign} {abs(coef):.4f} * {name}")
            equation = "Y = " + "".join(eq_parts)

        n = len(y_true_orig)
        k = X_clean.shape[1]
        r2_adj = 1 - (1 - r2) * (n - 1) / (n - k - 1)

        X_design = np.column_stack([np.ones(n), X_clean])
        try:
            residuals = y_true_orig - pred_orig
            mse = np.sum(residuals ** 2) / (n - k - 1)
            cov_matrix = mse * np.linalg.inv(X_design.T @ X_design)
            std_errors = np.sqrt(np.diag(cov_matrix))
            t_intercept = model.intercept_ / std_errors[0]
            t_stats = model.coef_ / std_errors[1:]
            p_intercept = 2 * (1 - t.cdf(np.abs(t_intercept), n - k - 1))
            p_values_coef = [2 * (1 - t.cdf(np.abs(t_stat), n - k - 1)) for t_stat in t_stats]
        except np.linalg.LinAlgError:
            t_intercept = np.nan; t_stats = [np.nan]*k; p_intercept = None; p_values_coef = [None]*k; mse = np.nan

        if n > k+1 and mse is not None and mse > 0 and r2 < 1:
            f_stat = (r2 / k) / ((1 - r2) / (n - k - 1))
            p_value_model = 1 - stats.f.cdf(f_stat, k, n - k - 1)
        else:
            f_stat = float('inf') if r2 == 1 else 0.0
            p_value_model = 0.0 if r2 == 1 else 1.0

        p_vals = {}
        t_vals = {}
        for i, name in enumerate(coef_names):
            p_vals[name] = p_values_coef[i] if i < len(p_values_coef) else None
            t_vals[name] = t_stats[i] if i < len(t_stats) else None

        results = {
            'y_name': y_name,
            'x_names': self.x_names.copy(),
            'model_type': model_type,
            'equation': equation,
            'r_squared': r2,
            'r_squared_adjusted': r2_adj,
            'correlation': corr,
            'predictions': pred_orig.tolist(),
            'coefficients': coeff_dict,
            'p_values': p_vals,
            't_values': t_vals,
            'intercept': model.intercept_,
            'intercept_tstat': t_intercept,
            'intercept_pvalue': p_intercept,
            'f_statistic': f_stat,
            'p_value_model': p_value_model,
            'X_clean': X_clean.tolist(),
            'y_clean': y_true_orig.tolist(),
            'model': model,                       # для прогноза
            'poly_features': self._poly_features if model_type == "Полиномиальная" else None
        }
        return results

    def create_multiple_diagnostic_plot(self, reg_res):
        fig = Figure(figsize=(8, 6), facecolor='white')
        ax = fig.add_subplot(111)
        ax.set_facecolor('white')
        y_true = np.array(reg_res['y_clean'])
        y_pred = np.array(reg_res['predictions'])
        ax.scatter(y_true, y_pred, color='#4CAF50', s=80, alpha=0.7)
        min_val = min(y_true.min(), y_pred.min())
        max_val = max(y_true.max(), y_pred.max())
        ax.plot([min_val, max_val], [min_val, max_val], 'r--', linewidth=2)
        ax.set_xlabel('Фактические значения Y', fontsize=12, fontweight='bold')
        ax.set_ylabel('Предсказанные значения Y', fontsize=12, fontweight='bold')
        ax.set_title(f'Фактические vs Предсказанные\nR² = {reg_res["r_squared"]:.4f}', fontsize=12, fontweight='bold')
        ax.grid(True, alpha=0.3)
        fig.tight_layout()
        canvas = FigureCanvasTkAgg(fig, self.plots_container)
        canvas.draw()
        canvas.get_tk_widget().pack(pady=15, padx=10, fill=tk.BOTH, expand=True)
        self._canvases.append(canvas)

    def create_scatter_plots_for_multiple(self, y_name, x_names, x_values_dict, y_values):
        y = np.array(y_values)
        for x_name in x_names:
            x = np.array(x_values_dict[x_name])
            mask = ~(np.isnan(x) | np.isnan(y))
            x_clean, y_clean = x[mask], y[mask]
            if len(x_clean) < 3: continue
            slope, intercept, r_value, p_value, std_err = stats.linregress(x_clean, y_clean)
            r_squared = r_value ** 2
            fig = Figure(figsize=(7, 5), facecolor='white')
            ax = fig.add_subplot(111)
            ax.set_facecolor('white')
            ax.scatter(x_clean, y_clean, color='#4CAF50', s=60, alpha=0.7, label='Данные')
            x_sorted = np.sort(x_clean)
            ax.plot(x_sorted, slope * x_sorted + intercept, color='#FF6B6B', linewidth=2,
                    label=f'Линейный тренд: Y = {slope:.2f}·X + {intercept:.2f}\nR² = {r_squared:.3f}')
            ax.set_xlabel(x_name, fontsize=11, fontweight='bold')
            ax.set_ylabel(y_name, fontsize=11, fontweight='bold')
            ax.set_title(f'Зависимость {y_name} от {x_name}', fontsize=12, fontweight='bold')
            ax.grid(True, alpha=0.3)
            ax.legend(fontsize=9)
            fig.tight_layout()
            canvas = FigureCanvasTkAgg(fig, self.plots_container)
            canvas.draw()
            canvas.get_tk_widget().pack(pady=10, padx=10, fill=tk.BOTH, expand=True)
            self._canvases.append(canvas)

    def _format_pvalue(self, p):
        if p is None: return "—"
        if p < 0.001: return f"{p:.4e} ***"
        elif p < 0.01: return f"{p:.4f} **"
        elif p < 0.05: return f"{p:.4f} *"
        else: return f"{p:.4f}"

    # -------------------- Основной анализ --------------------
    def perform_analysis(self):
        if len(self.organizations) < 3:
            self.results_label.configure(text="⚠️ Недостаточно данных для проведения анализа.\nТребуется минимум 3 организации с полными данными.")
            return

        results_text = ""
        results_text += f"{'='*80}\nКОРРЕЛЯЦИОННО-РЕГРЕССИОННЫЙ АНАЛИЗ\nГод: {self.year}\n"

        if self.is_pair:
            results_text += f"Тип анализа: ПАРНАЯ РЕГРЕССИЯ\nТип модели: {self.model_type}\n"
            results_text += f"Независимая переменная (Y): {self.y_names[0]}\nЗависимая переменная (X): {self.x_names[0]}\n"
            results_text += f"{'='*80}\n\n"
            x_name, x_vals = self.x_names[0], self.x_values_dict[self.x_names[0]]
            for y_name in self.y_names:
                reg = self.perform_pair_regression(x_name, y_name, x_vals, self.y_values_dict[y_name])
                self.results[y_name] = reg

                x_arr = np.array(reg['x'])
                y_arr = np.array(reg['y'])
                n = len(x_arr)
                slope = reg.get('slope', np.nan)
                intercept = reg.get('intercept', np.nan)
                r2 = reg['r_squared']
                r = reg['correlation']

                # Статистики для линейной модели
                if reg['model_type'] == "Линейная" and 'slope' in reg:
                    y_pred = reg['predictions']
                    residuals = y_arr - y_pred
                    mse = np.sum(residuals**2) / (n-2)
                    se_slope = np.sqrt(mse / np.sum((x_arr - np.mean(x_arr))**2))
                    se_intercept = np.sqrt(mse * (1/n + np.mean(x_arr)**2 / np.sum((x_arr - np.mean(x_arr))**2)))
                    t_slope = slope / se_slope
                    t_intercept = intercept / se_intercept
                    p_slope = 2*(1 - t.cdf(abs(t_slope), n-2))
                    p_intercept = 2*(1 - t.cdf(abs(t_intercept), n-2))
                else:
                    p_slope = reg.get('p_value', None)
                    p_intercept = None
                    t_slope = t_intercept = None

                results_text += f"Уравнение регрессии: {reg['equation']}\n\n"
                results_text += f"Коэффициент детерминации R² = {r2:.4f}\n"
                results_text += f"Коэффициент корреляции r = {r:.4f}\n"
                corr_abs = abs(r)
                if corr_abs >= 0.7:
                    strength = "Сильная"
                elif corr_abs >= 0.5:
                    strength = "Средняя"
                elif corr_abs >= 0.3:
                    strength = "Слабая"
                else:
                    strength = "Очень слабая"
                direction = "положительная" if r > 0 else "отрицательная"
                results_text += f"Характер связи: {strength} {direction} корреляция\n"
                results_text += "  (|r| > 0.7 — сильная, 0.5–0.7 — средняя, 0.3–0.5 — слабая, < 0.3 — очень слабая; знак указывает направление)\n"
                results_text += f"Доля объяснённой дисперсии: {r2 * 100:.1f}%\n"
                if reg.get('p_value') is not None or p_slope is not None:
                    results_text += f"p-value (значимость модели) = {self._format_pvalue(reg.get('p_value', p_slope))}\n"
                    results_text += "  (p-value < 0.05 — модель статистически значима)\n"
                results_text += "\n"

                results_text += "Оценки коэффициентов:\n"
                if reg['model_type'] == "Линейная":
                    results_text += f"  • Свободный член = {intercept:.4f}\n"
                    if t_intercept is not None and p_intercept is not None:
                        results_text += f"    t-статистика = {t_intercept:.4f}, p-value = {self._format_pvalue(p_intercept)}\n"
                    results_text += f"  • Коэффициент при X = {slope:.4f}\n"
                    if t_slope is not None and p_slope is not None:
                        results_text += f"    t-статистика = {t_slope:.4f}, p-value = {self._format_pvalue(reg.get('p_value', p_slope))}\n"
                else:
                    for k, v in reg.items():
                        if k in ['a','b','c']:
                            results_text += f"  • {k} = {v:.4f}\n"
                    if reg.get('p_value') is not None:
                        results_text += f"  • p-value для коэффициента при X = {self._format_pvalue(reg['p_value'])}\n"

                results_text += "\nПояснение: p-value — это вероятность ошибочно отвергнуть гипотезу о том, что коэффициент равен нулю.\n"
                results_text += "  p<0.05. Чем меньше p-value, тем значимее влияние фактора.\n\n"

                self.create_pair_plot(y_name, reg)

                # Сохранение модели для прогноза
                if reg['model_type'] == "Линейная":
                    x_arr = np.array(reg['x'])
                    y_arr = np.array(reg['y'])
                    y_pred = np.array(reg['predictions'])
                    residuals = y_arr - y_pred
                    mse = np.sum(residuals**2) / (len(x_arr)-2)
                    mean_x = np.mean(x_arr)
                    ssx = np.sum((x_arr - mean_x)**2)
                    self.regression_models[y_name] = {
                        'model_type': 'Линейная',
                        'slope': reg['slope'],
                        'intercept': reg['intercept'],
                        'n': len(x_arr),
                        'mean_x': mean_x,
                        'ssx': ssx,
                        'mse': mse
                    }
                elif reg['model_type'] == "Степенная":
                    self.regression_models[y_name] = {'model_type': 'Степенная', 'a': reg['a'], 'b': reg['b']}
                elif reg['model_type'] == "Экспоненциальная":
                    self.regression_models[y_name] = {'model_type': 'Экспоненциальная', 'a': reg['a'], 'b': reg['b']}
                elif reg['model_type'] == "Полиномиальная":
                    self.regression_models[y_name] = {'model_type': 'Полиномиальная', 'a': reg['a'], 'b': reg['b'], 'c': reg['c']}

        elif self.is_multiple:
            results_text += f"Тип анализа: МНОЖЕСТВЕННАЯ РЕГРЕССИЯ\nТип модели: {self.model_type}\n"
            results_text += f"Независимая переменная (Y): {self.y_names[0]}\nЗависимые переменные (X): {', '.join(self.x_names)}\n"
            results_text += f"{'='*80}\n\n"
            for y_name in self.y_names:
                reg = self.perform_multiple_regression(y_name, self.model_type)
                if reg is None:
                    results_text += f"⚠️ Для Y = {y_name} недостаточно данных для множественной регрессии\n\n"
                    continue
                self.results[y_name] = reg
                self.regression_models[y_name] = {
                    'model_type': reg['model_type'],
                    'model': reg['model'],
                    'poly_features': reg.get('poly_features')
                }

                results_text += f"Уравнение регрессии:\n{reg['equation']}\n\n"
                results_text += f"Коэффициент детерминации R² = {reg['r_squared']:.4f}\n"
                results_text += f"Скорректированный R² (Adj. R²) = {reg['r_squared_adjusted']:.4f}\n"
                if reg.get('p_value_model') is not None:
                    results_text += f"F-статистика = {reg['f_statistic']:.4f}, p-value для модели = {self._format_pvalue(reg['p_value_model'])}\n"
                    results_text += "  (если p-value < 0.05, модель в целом статистически значима)\n"
                results_text += f"Множественный коэффициент корреляции R = {reg['correlation']:.4f}\n"
                results_text += "  (Adj. R² штрафует за добавление лишних переменных; чем ближе к R², тем лучше)\n\n"

                results_text += "Коэффициенты регрессии:\n"
                results_text += f"  • Свободный член (const): {reg['intercept']:.4f}\n"
                if reg.get('intercept_tstat') is not None and reg.get('intercept_pvalue') is not None:
                    results_text += f"    t-статистика = {reg['intercept_tstat']:.4f}, p-value = {self._format_pvalue(reg['intercept_pvalue'])}\n"

                for x_name, coef in reg['coefficients'].items():
                    p_val = reg['p_values'].get(x_name)
                    t_val = reg['t_values'].get(x_name)
                    p_text = self._format_pvalue(p_val) if p_val is not None else "—"
                    sig_mark = " (значим)" if (p_val is not None and p_val < 0.05) else ""
                    t_text = f", t = {t_val:.4f}" if t_val is not None else ""
                    results_text += f"  • {x_name}: β = {coef:.4f}{t_text}, p-value = {p_text}{sig_mark}\n"
                results_text += "\nПояснение: p-value — это вероятность ошибочно отвергнуть гипотезу о том, что коэффициент равен нулю.\n"
                results_text += "  p<0.05. Чем меньше p-value, тем значимее влияние фактора.\n\n"

                # Графики
                self.create_multiple_diagnostic_plot(reg)
                y_values_for_plot = self.y_values_dict[y_name]
                self.create_scatter_plots_for_multiple(y_name, self.x_names, self.x_values_dict, y_values_for_plot)

        self.results_label.configure(text=results_text)
        self.fill_data_table()