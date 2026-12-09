# از پیام آشفته تا فرم مرتب

این پوشه پروژهٔ اولیهٔ تمرین است. شرح کامل کار در صفحهٔ تمرین در کوئرا آمده است.

## نصب

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## دستورها

| کار | دستور |
| :-: | :-: |
| اجرای تست‌های نمونهٔ کوئرا | `python -m unittest -v test.sample_test` |
| اجرای تست‌های خودمان | `python -m unittest discover tests` |
| اجرای ریپلی و ساختن `evidence/results.csv` | `python -m src evaluate` |
| پیش‌نمایش بررسی لایو (چیزی فرستاده نمی‌شود) | `python -m src live --prompt student_revision` |
| بررسی لایو واقعی | `python -m src live --prompt student_revision --confirm` |
| پیشنهاد مدل از روی پروفایل‌های ثابت | `python -m src recommend` |

حالت پیش‌فرض ریپلی است و به کلید یا اینترنت نیاز ندارد. برای حالت لایو، فایل `.env.example` را به `.env` کپی کنید و مقدارهایی را که تیم دوره اعلام می‌کند در آن بنویسید.
