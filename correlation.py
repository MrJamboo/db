import pandas as pd
import statsmodels.api as sm
import seaborn as sns
import matplotlib.pyplot as plt

# Загрузка данных из Excel
file_path = '123.xlsx'
sheet_name = 'данные'

df = pd.read_excel(file_path, sheet_name=sheet_name)
print(df)
# Удаление ненужных столбцов
df = df.drop(columns=['Субъект РФ'])


# Проверка корреляций только для числовых столбцов
correlation_matrix = df.corr()

# Подготовка данных для регрессии
X = df[['Количество занятых, тыс. чел.', 'Отгрузка в обрабатывающих производствах, млн. руб.', 'Производство энергии, млн. руб.']]
Y = df['Поступление налогов, млн. руб.']

# Удаление строк с пропущенными значениями
X = X.dropna()
Y = Y.dropna()

# Убедитесь, что размерности X и Y совпадают после удаления NaN
min_length = min(len(X), len(Y))
X = X.iloc[:min_length]
Y = Y.iloc[:min_length]

# Добавляем константу и строим регрессионную модель
X = sm.add_constant(X)
model = sm.OLS(Y, X).fit()

# Создание графического окна с двумя областями
fig, axes = plt.subplots(1, 2, figsize=(18, 8))

# Визуализация корреляционной матрицы
sns.heatmap(correlation_matrix, annot=True, cbar = False, cmap='coolwarm', fmt=".2f", ax=axes[0])
axes[0].set_title('Корреляционная матрица')
#axes[0].axis('off')

# Уменьшение области тепловой карты
pos = axes[0].get_position()  # Получаем текущую позицию
axes[0].set_position([0.1, 0.4, pos.width * 0.7, pos.height * 0.7])  # Уменьшаем ширину и высоту на 30%

# Вывод результатов регрессионной модели в виде текста
axes[1].text(-0.4, -0.07, str(model.summary()), {'fontsize': 10}, fontproperties = 'monospace')
axes[1].axis('off')
axes[1].set_title('Результаты регрессионной модели')

pos = axes[1].get_position()  # Получаем текущую позицию
axes[1].set_position([0.5, 0.4, pos.width * 0.7, pos.height * 0.7])  # Уменьшаем ширину и высоту на 30%

print(str(model.summary())[150:250])

plt.show()
