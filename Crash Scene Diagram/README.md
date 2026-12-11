# v3 圖證延伸推論

開啟 `index.html` 進入48案互動地圖。v3保留v2已合併的97個熱區，依41條候選肇因尋找支持、反證及未知條件，再以10條可操作規則產生圖證支持的延伸診斷。保留43條v2抽象規則供比較，不匯入專家個案答案作為本輪答案。

## 結果與資料

- `CaseNNN/caseNNN_diagnosis.json`：整體熱區及既有路肢的問題、邏輯、信心。`ExtendedDesignHypothesis`是v3延伸，`BaseDiagnosisLogic`保留同標籤的v2推論。
- `caseNNN_hotspot_map.html`：地圖、各熱區／路肢診斷表、左轉檢查流程、可篩選的候選肇因查證表；可開原圖與航照。
- `caseNNN_design_review.json`：代表圖的可見設施事實、觀察範圍、原圖路徑及SHA256。未知不是缺少設施。
- `caseNNN_cause_assessment.json`：候選肇因、反證、待查證據、分支流程及規則啟動紀錄。待查項不等於缺失。
- `caseNNN_hotspots.geojson`：保留v2熱區範圍、主分類、方向歸屬並更新診斷索引。
- `caseNNN_design_checks.geojson`：每個受診斷路肢在熱區包絡的檢查索引；不是視距／道路設計的實測範圍。
- `caseNNN_crash_symbols.geojson`、`caseNNN_all_contact_events.geojson`：沿用共用圖元與已核對的方向；沒有改繪圖元或鏡射。
- `inference_rules/inference_rules.json`及HTML：本次推論規則、41條原參考、必要證據及不能推論的條件；v2規則另留快照。
- `baseline/`：對應v2診斷、地圖、熱區及來源紀錄快照。原v2不修改。
- `validation.json`、`interactive_validation.json`、`qa/overview_validation.json`：來源及資料核對、48案互動與總覽查核。

所有方向使用原Intersection的LegID／CarriagewayID。主表只列有問題圖證的路肢；其他參與通路仍在圖證稽核。個案識別碼只供證據追溯，不以個別事故作最終診斷單位。

## 推論界限

已確認直左共用帶才推論專用功能不足；已有專用道則再查偏移、等待位置及視線。**無偏心本身不是已證實肇因**，需要可測的偏移及實際遮擋支持；本批未取得兩者俱全的證據，沒有強配Problem_03。既有導引、保護時相、轉向管制均作為反證或限制。

施工／停靠／入格只套用具證據的車道或時期子群。主要及附加接觸依case_id去重；同一事故不能當多件。單件子群降低信心。所有ConfirmedCause維持null，Low／Medium是質性證據完整性，不是事故肇因機率。

本輪補核48案代表事故圖與既有航照，完整803張來源的觀察沿用v2既有事實並驗證SHA256，沒有宣稱本輪重新逐張目視全部來源。航照與事故日期不保證一致；時相、眼高視線、車速、排隊及交通需求需補動態資料。case014、case056、case062缺事故圖，保留缺資料狀態。

## 重建與驗證

在本輸出目錄執行（Python須可用；分析核心用標準函式庫，HTML另需beautifulsoup4）：

```text
python program/test_extended.py
python program/build_knowledge.py
python program/build_v3.py
python program/validate_v3.py
node program/verify_public.cjs <本v3目錄>
node program/preview_public.cjs <本v3目錄>
```

建置從每案baseline快照與design_review輸入重算，不累加前次延伸結果。來源驗證需原G槽資料仍可讀。互動驗證使用本機Playwright與Edge；可調整程式開頭的Playwright路徑。程式輸出HTML使用離線資產，不依賴網路地圖。

同步到Intersection時使用獨立`crash_scene_diagram_v3`子資料夾，不修改原GIS、v1、v2或共用圖元庫。部署紀錄見`deployment_validation.json`。

## 對外報告介面

HTML已改為以路口名稱為主標、案例碼小字的閱讀版；開發note、規則／資料連結與稽核附錄不在對外介面顯示。每個熱區均有道路配置、交通運作及現場證據的後續檢查流程，左轉為其中一類。原診斷JSON與GIS資料未變。

僅重建顯示可用 `python program/public_report.py`，不重算診斷；顯示驗證見html_presentation_validation.json及public_interactive_validation.json；同步紀錄見html_presentation_deployment.json。

## 可能問題與後續人工檢核

PublicReport_1.2以具體圖面線索為必要門檻，不再羅列參考肇因或未知設施。48案重新篩選後保留48項（55筆具體線索支持的來源合併），沒有足夠線索者留空，不代表路口無問題。各項按機制及原路肢合併，逐熱區保留線索、推論、時期／車道限制及人工查核。

資料在每案caseNNN_pending_review.json及all_pending_reviews.json；SelectionAudit記錄每個舊來源保留或篩除原因。規則見inference_rules/image_grounded_pending_policy.json，產製程式為grounded_pending.py。G01僅接受原圖有直行功能與實際左轉的具體對照，合法條件仍須查核。

前方熱區選單、按鈕、地圖熱區、重設及可能問題區的選單共用同一選擇狀態。選單一熱區只顯示該區的問題與證據脈絡；選全部清除額外搜尋／信心限制並恢復全部。看圖不改熱區。

重建：python program/public_report.py；資料驗證：python program/validate_public.py；門檻測試：python program/test_grounded_pending.py；互動驗證：node program/verify_pending.cjs <v3目錄>。核心診斷及GeoJSON未修改。
