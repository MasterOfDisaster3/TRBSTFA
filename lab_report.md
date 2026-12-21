# Laborbericht 2026-12-21 16:30 UTC

Gegenprobe = Netto-Ergebnis in vier früheren Zeitfenstern (hätte die Strategie auch früher funktioniert?).

| Aktie | Marktlage | Ergebnis | Strategie | Test netto % | Kaufen-und-Halten % | Sharpe Strategie / K&H | Gegenprobe früher | Hinweis |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| AMZN | aufwaerts | behalten | rsi_reversion(4, 25, 70) | 22.0 | -19.3 | 1.16 / -0.55 | 2/3 im Plus (–, +11.7, +1.1, -4.8) | Bestehende Strategie bleibt besser |
| AMZN | abwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| AMZN | seitwaerts | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| AMZN | volatil | keine | – | – | – | – | – | Kein Kandidat besteht den Test, Bot bleibt in Cash |
| ANT | alle | keine | – | – | – | – | – | Zu wenig Kursdaten |

## Nachbetrachtung (Sprachmodell)

Geschlossene Trades seit 2026-12-21: 0, Ergebnis +0.00 USD, Gebühren 0.00 USD.

**Lehren:**
- Strategie应及时调整以应对结构性变化
- AI领域的发展可能会影响相关公司
- 新闻中的信息应及时分析以避免错过重大机会
- 长期稳定的ETF可能需要定期重新评估
- 关注市场情绪和宏观指标以优化交易决策

**Fehlende Informationen:**
- 特定公司发布的财报日期和内容
- 重要行业趋势和政策变化
- 竞争对手和行业领先者的策略和动向

**Verpasste oder falsch gehandelte Bewegungen:**
- AAPL: 未注意到Google的策略变化
- META: 未考虑云服务市场的变化
- AMZN: 未考虑到AI策略和业务模式的变化
- ANT: 未及时调整策略以应对亚马逊的投资动向
- NVDA: 未注意到AI领域的发展

## IPO-Analyse ANT

Seit Börsengang 2026-11-19 (22 Handelstage): Kurs 140.15 USD, Ausgabepreis 83.0 USD (+68.9 %).
Schwankung (annualisiert) 103 %, durchschnittliche Tagesspanne (ATR) 11.75 USD.

| Marke | USD |
| --- | --- |
| Allzeithoch | 155.99 |
| 5-Tage-Schnitt | 138.67 |
| 10-Tage-Schnitt | 128.97 |
| Anker (VWAP seit IPO) | 110.20 |
| Kaufzone | 128.97–138.67 |
| Stop-Abstand (2 x ATR) | 23.51 |

**Entscheidung jetzt:** abwarten – Terminfenster: Aufnahme in den Nasdaq-100 (Indexfonds kaufen vorher, danach oft Gegenbewegung) am 2026-12-21, keine neuen Käufe

**Termine:**
- 2026-12-21: Aufnahme in den Nasdaq-100 (Indexfonds kaufen vorher, danach oft Gegenbewegung)
- 2027-01-05: Ende der zweiten Lock-up-Tranche (rund 303 Mio. Aktien frei handelbar)

**Lerntest kurzer Strategien auf Stundenkerzen** (sehr kurze Historie, nur Hinweis):

| Strategie | Training % | Test % | Trades Test | max. Rückgang Test % | Kaufen und Halten Test % |
| --- | --- | --- | --- | --- | --- |
| sma_cross(5, 20) | +20.1 | +13.6 | 1 | 11.3 | +13.6 |
| sma_cross(8, 35) | +18.9 | +13.6 | 1 | 11.3 | +13.6 |
| rsi_reversion(2, 10, 60) | +1.5 | +0.0 | 0 | 0.0 | +13.6 |
| rsi_reversion(5, 25, 70) | +4.9 | +0.0 | 0 | 0.0 | +13.6 |
| breakout(20, 10) | +9.4 | +13.6 | 1 | 11.3 | +13.6 |
| breakout(35, 14) | +11.9 | +13.6 | 1 | 11.3 | +13.6 |

Nullhypothese: IPO-Aufwärtstrend intakt. Widerlegt bei Schluss unter dem Anker oder zwei Verlusttrades in Folge.


## Lagebild (Makro, Geopolitik, Abhängigkeiten)

Makro, Veränderung 5 Tage: Rohöl WTI (CL=F) +4.5 %, Rohöl Brent (BZ=F) +3.6 %, Weizen (ZW=F) +5.7 %, Gold (GC=F) -1.2 %, Erdgas (NG=F) -12.4 %, Volatilitätsindex VIX (^VIX) -29.5 %, US-Zinsen 10 Jahre (^TNX) +3.3 %, Euro in Dollar (EURUSD=X) -0.7 %

| Aktie | Einschätzung | Begründung | verfolgt |
| --- | --- | --- | --- |
| AMZN | neutral | Die positiven Schlagzeilen und die steigenden Kurse bei Amazon und seinen verwandten Aktien deuten auf gute Wachstumspotenziale hin, trotz der steigenden Ölpreise. Die geopolitischen Unsicherheiten und die höhere Volatilität könnten aber Risiken darstellen. | AMZN, AMZN.P, GOOGL, NFLX, CL=F, OIL, Cloud Services, E-commerce, Streaming Services, Oil Prices |
| ANT | neutral | Die Kursentwicklung von ANT ist positiv, obwohl es ein 10%-Sturz auf dem ersten Tag in der Nasdaq-100 gab. Die Schlagzeilen deuten auf wachsende Interaktionen in der AI-Szene hin, was zukünftige Chancen suggeriert, trotz der negativen Nachrichten. Makrobedingungen sind jedoch ziemlich neutral, da einige Rohstoffe steigen, andere fallen, was den Trend unbestimmt lässt. | ANTG, VOD, NTT, CL=F, OIL, 5G-Technologie, Corona-Impfung, Digitalisierung, Globaler Wettbewerb |

## Ideen des Sprachmodells

基於過去的測試結果和市場狀況，提出新的參數設定以優化策略。

- rsi_reversion(2, 20, 80): 在高度波動的市場中，需要更靈活的RSI反轉策略。
- trend_rsi(2, 10, 65, 90): 在市場趨勢不明顯時，使用更靈活的RSI趨勢策略。
- trend_rsi(2, 20, 70, 100): 在波動較小的市場中，利用RSI趨勢策略捕捉趨勢。
- rsi_reversion(4, 30, 80): 在市場波動較大時，使用RSI反轉策略。

Jede Idee wurde wie alle Kandidaten im Backtest geprüft; übernommen nur, was besteht (siehe Tabelle oben).
