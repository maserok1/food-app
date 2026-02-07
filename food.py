from flask import Flask, render_template, request, url_for, redirect
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import io
import base64

app = Flask(__name__)

#Приведение данных к формату системы
def load_products():
    df = pd.read_excel("DB.xlsm")

    df = df.rename(columns={
        "Продукты": "product",
        "Ккал": "calories",
        "Белки": "protein",
        "Жиры": "fat",
        "Угл": "carbs"
    })

    return df

# Словарь для перевода английских параметров в русские
metric_translation = {
    "Calories": "Калории",
    "Protein": "Белок",
    "Fat": "Жиры",
    "Carbohydrates": "Углеводы"
}

# Cловарь соответствия для вывода графиков
metric_map = {
    "Калории": "calories",
    "Белок": "protein",
    "Жиры": "fat",
    "Углеводы": "carbohydrates"
}


@app.route("/", methods=["GET", "POST"])
def index():
    df = load_products()

    # --- Добавление нового продукта ---
    if request.method == "POST":
        new_product = request.form.get("new_product", "").strip()
        new_calories = request.form.get("new_calories")
        new_protein = request.form.get("new_protein")
        new_fat = request.form.get("new_fat")
        new_carbohydrates = request.form.get("new_carbohydrates")

        if all([new_product, new_calories, new_protein, new_fat, new_carbohydrates]):
            new_row = {
                "product": new_product,
                "calories": float(new_calories),
                "protein": float(new_protein),
                "fat": float(new_fat),
                "carbs": float(new_carbohydrates),
                "image": "default.png"
            }

            df = pd.concat([df, pd.DataFrame([new_row])], ignore_index=True)
            df = df.sort_values(by="product").reset_index(drop=True)

            # (опционально) сохранить обратно в Excel
            df.to_excel("DB.xlsm", index=False, engine="openpyxl")

    # --- Подготовка данных для интерфейса ---
    products = list(zip(
        df["product"].tolist(),
        df["image"].fillna("default.png").tolist()
    ))

    return render_template(
        "index.html",
        products=products,
        avg_calories=None
    )

@app.route("/plot", methods=["POST"])
def plot():
    selected_products = request.form.getlist("products")
    selected_metrics = request.form.getlist("metrics")

    if not selected_products or not selected_metrics:
        return "Ошибка: выберите продукты и параметры", 400

    df = load_products()
    # Фильтрация DataFrame
    filtered_df = df[df["product"].isin(selected_products)]

    plots = []

    for metric in selected_metrics:
        fig, ax = plt.subplots(figsize=(6, 4))

        column = metric_map.get(metric)
        if column not in filtered_df.columns:
            continue

        sns.barplot(
            x="product",
            y=column,
            data=filtered_df,
            ax=ax
        )

        ax.set_xlabel("Продукты")
        ax.set_ylabel(metric)
        ax.set_title(f"{metric} (на 100 г)")
        plt.xticks(rotation=30)

        buf = io.BytesIO()
        plt.savefig(buf, format="png", bbox_inches="tight")
        buf.seek(0)

        plot_data = base64.b64encode(buf.read()).decode("utf-8")
        buf.close()
        plt.close(fig)

        plots.append(plot_data)

    # Возврат ответа
    return render_template(
        "plot.html",
        plots=plots
    )

if __name__ == "__main__":
    app.run()
