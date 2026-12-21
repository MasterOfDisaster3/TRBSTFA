# Laborbericht 2026-12-21 18:05 UTC

Gegenprobe = Netto-Ergebnis in vier früheren Zeitfenstern (hätte die Strategie auch früher funktioniert?).

| Aktie | Marktlage | Ergebnis | Strategie | Test netto % | Kaufen-und-Halten % | Sharpe Strategie / K&H | Gegenprobe früher | Hinweis |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| GOOGL | aufwaerts | behalten | rsi_reversion(14, 30, 65) | 22.4 | 29.4 | 2.17 / 0.89 | 2/2 im Plus (–, –, +5.2, +0.5) | Bestehende Strategie bleibt besser |
| GOOGL | abwaerts | behalten | rsi_reversion(2, 10, 88) | 6.2 | -1.6 | 0.96 / -0.14 | 2/2 im Plus (+17.3, –, –, +14.5) | Bestehende Strategie bleibt besser |
| GOOGL | seitwaerts | behalten | sma_cross(12, 200) | 5.3 | -7.8 | 0.77 / -0.45 | 4/4 im Plus (+21.1, +2.8, +1.2, +8.2) | Kein besserer Kandidat gefunden |
| GOOGL | volatil | behalten | rsi_reversion(3, 20, 65) | 18.1 | -2.9 | 1.41 / -0.13 | 1/1 im Plus (–, –, –, +3.6) | Bestehende Strategie bleibt besser |

## Nachbetrachtung (Sprachmodell)

Geschlossene Trades seit 2026-12-21: 0, Ergebnis +0.00 USD, Gebühren 0.00 USD.

**Lehren:**
- Strategie应及时调整以应对市场动态变化，而不仅仅是依赖固定策略。
- 需要更紧密地监控市场情绪和潜在的长期战略变化，以避免过度反应短期噪音。
- 需要整合更多宏观数据，以更好地评估市场总体趋势，而不是仅依赖个别新闻事件。

**Fehlende Informationen:**
- 公司特定的财报公告、业绩报告等
- 行业特定的新闻和趋势
- 宏观经济的详细数据，如GDP增长率、失业率等

**Verpasste oder falsch gehandelte Bewegungen:**
- AMZN: 没有及时识别与Zipline的合作可能带来的长期战略变化
- GOOGL: 没有预见Amazon与AI购物实体的合作可能带来的市场反应
- META: 没有注意到AI领域的整体发展趋势
- ANT: 没有区分市场情绪波动与实际公司基本面的变化
- NVDA: 没有识别出AI领域公司之间的竞争关系可能带来的影响

## Lagebild (Makro, Geopolitik, Abhängigkeiten)

Makro, Veränderung 5 Tage: Rohöl WTI (CL=F) +4.8 %, Rohöl Brent (BZ=F) +3.9 %, Weizen (ZW=F) +5.7 %, Gold (GC=F) -1.3 %, Erdgas (NG=F) -11.0 %, Volatilitätsindex VIX (^VIX) -29.5 %, US-Zinsen 10 Jahre (^TNX) +3.2 %, Euro in Dollar (EURUSD=X) -0.8 %

| Aktie | Einschätzung | Begründung | verfolgt |
| --- | --- | --- | --- |
| GOOGL | positiv | Die Aktie GOOGL profitiert von positiven Schlagzeilen und der steigenden Aktienkursentwicklung. Im Makro-Markt zeichnen sich Werte für Gold und Erdgas vor, was potenzielle negative Auswirkungen haben könnte, aber die verringerte Volatilität und die Stärkung des Euro in Bezug auf den Dollar sind positiv. Das Semikondensator-Sektor-Sentiment ist ebenfalls positiv. | GOOG, AMZN, FB, NFLX, INTC, Semiconductor Sector, Tech Market Trends, Monetary Policy, Trade Policies |

## Ideen des Sprachmodells

Basiert auf den Ergebnissen, ist es wichtig, dass die Strategien flexibel angepasst werden, um Marktveränderungen und spezifische Aktienbewegungen besser zu verfolgen. Hier sind einige neue Parametervarianten, die diese Forderungen erfüllen.

- rsi_reversion(3, 15, 65): Mittlere RSI-Periode und -Wert, um Balance zwischen Überkauft und Umschwung zu finden.
- trend_rsi(2, 5, 80, 150): Kurze RSI-Periode und lange Trends, um schnelle Reaktionen auf kurzfristige Trends zu ermöglichen.
- rsi_reversion(5, 30, 75): Langfristige RSI-Periode, um langfristige Trends besser zu erkennen und zu handeln.
- trend_rsi(2, 10, 80, 100): Kurze RSI-Periode und kurze Trends, um schnelle Reaktionen auf kurze Trends zu ermöglichen.

Jede Idee wurde wie alle Kandidaten im Backtest geprüft; übernommen nur, was besteht (siehe Tabelle oben).
