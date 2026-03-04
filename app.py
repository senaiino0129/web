from flask import Flask, request, render_template_string
import pandas as pd
import io
import base64
import matplotlib.pyplot as plt
import matplotlib

# 日本語フォント（Windows）
matplotlib.rcParams['font.family'] = 'Meiryo'

app = Flask(__name__)

# 教科
subjects = ["国語","数学","英語","理科","社会","音楽","美術","保体","技・家"]

# ---------- CSVチェック ----------
def check_csv_columns(df):
    required_columns = ["クラス"] + subjects

    for col in required_columns:
        if col not in df.columns:
            return False

    return True

# ---------- コメント生成 ----------
def generate_comment(grade_avg_dict):

    low_subjects = []

    for subject, avg in grade_avg_dict.items():
        if avg < 70:
            low_subjects.append(subject)

    if low_subjects:
        return "注意： " + "、".join(low_subjects) + " の平均点が低めです。復習を推奨します。"

    return "全体的に良好な成績です。"

# ---------- HTML ----------
html = """
<h1>テスト後分析サイト</h1>

<form method="POST" enctype="multipart/form-data">
CSVファイル：
<input type="file" name="file">
<br><br>
<input type="submit" value="分析開始">
</form>

<h2>{{ result|safe }}</h2>

{% if graph %}
<img src="data:image/png;base64,{{ graph }}">
{% endif %}
"""

# ---------- メイン処理 ----------
@app.route("/", methods=["GET","POST"])
def home():

    result_text = ""
    graph = ""

    if request.method == "POST":

        file = request.files["file"]
        df = pd.read_csv(file)

        # CSV安全チェック
        if not check_csv_columns(df):
            return render_template_string(html,
                result="CSVの列名が正しくありません",
                graph="")

        class_list = df["クラス"].unique()

        # ---------- クラス平均表 ----------
        result_text += "<h3>【クラス平均】</h3>"
        result_text += "<table border='1'><tr><th>クラス</th>"

        for subject in subjects:
            result_text += f"<th>{subject}</th>"
        result_text += "</tr>"

        class_avg_dict = {}

        for cls in class_list:

            cls_df = df[df["クラス"] == cls]

            result_text += f"<tr><td>{cls}組</td>"

            subject_avgs = []

            for subject in subjects:
                avg = cls_df[subject].mean()
                subject_avgs.append(avg)

                result_text += f"<td>{avg:.1f}</td>"

            result_text += "</tr>"

            class_avg_dict[cls] = sum(subject_avgs)/len(subject_avgs)

        result_text += "</table>"

        # ---------- 学年平均 ----------
        result_text += "<h3>【学年平均】</h3>"
        result_text += "<table border='1'>"
        result_text += "<tr><th>教科</th><th>平均点</th></tr>"

        grade_avg_dict = {}

        for subject in subjects:
            avg = df[subject].mean()
            grade_avg_dict[subject] = avg

            result_text += f"<tr><td>{subject}</td><td>{avg:.1f}</td></tr>"

        result_text += "</table>"

        # ---------- コメント ----------
        comment = generate_comment(grade_avg_dict)

        result_text += "<h3>【分析コメント】</h3>"
        result_text += "<p>" + comment + "</p>"

        # ---------- グラフ ----------
        plt.figure(figsize=(6,4))

        plt.bar(class_avg_dict.keys(), class_avg_dict.values())

        plt.xlabel("クラス")
        plt.ylabel("平均点")
        plt.title("クラス平均比較")

        plt.tight_layout()

        buf = io.BytesIO()
        plt.savefig(buf, format="png")
        buf.seek(0)

        graph = base64.b64encode(buf.getvalue()).decode()
        plt.close()

    return render_template_string(html, result=result_text, graph=graph)

# ---------- 起動 ----------
import os

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)