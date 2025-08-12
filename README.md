
# 台股比價分析工具（Streamlit）

互動式比較多檔台股走勢、蠟燭圖與統計指標，適合投資研究與教學展示。

## Demo（部署到 Streamlit Cloud）

1. 將此專案上傳到你的 GitHub（公開倉庫）。
2. 前往 https://share.streamlit.io ，點選 *Deploy an app*。
3. 連結你的 GitHub 倉庫，選擇分支與 `streamlit_app.py` 為主要檔案。
4. 首次部署約需數分鐘，完成後會取得公開網址。

## 本地執行

```bash
pip install -r requirements.txt
streamlit run streamlit_app.py
```

## 功能
- 一次輸入多檔股票（自動補 `.TW` 後綴）
- 批次下載 Yahoo Finance 資料（含快取）
- 蠟燭圖、收盤價折線圖、標準化表現比較
- 統計表（含年化波動率）

## 結構
```
.
├── streamlit_app.py
├── requirements.txt
└── .streamlit
    └── config.toml
```
