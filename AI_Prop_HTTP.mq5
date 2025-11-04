//+------------------------------------------------------------------+
//|                                        AI_Prop_HTTP.mq5          |
//+------------------------------------------------------------------+
#property copyright "Grok AI Prop Trading"
#property version   "1.01"
#property strict

#include <Trade\Trade.mqh>
#include <Http.mqh>

input double LotSize   = 0.1;
input int    Slippage  = 3;
input int    Magic     = 123456;

CTrade trade;
CHttp http;

string SERVER_URL = "http://127.0.0.1:5000/predict";
datetime last_bar = 0;

//+------------------------------------------------------------------+
int OnInit()
{
   Print("AI_Prop_HTTP: Експерт запущено. Чекаємо новий бар M5...");
   return(INIT_SUCCEEDED);
}

//+------------------------------------------------------------------+
void OnTick()
{
   // НОВИЙ БАР?
   datetime time_current[1];
   if(CopyTime(_Symbol, PERIOD_M5, 0, 1, time_current) != 1) return;
   if(time_current[0] == last_bar) return;
   last_bar = time_current[0];

   // ІНДИКАТОРИ
   int rsi_handle = iRSI(_Symbol, PERIOD_M5, 14, PRICE_CLOSE);
   int macd_handle = iMACD(_Symbol, PERIOD_M5, 12, 26, 9, PRICE_CLOSE);
   int stoch_handle = iStochastic(_Symbol, PERIOD_M5, 14, 3, 3, MODE_SMA, STO_LOWHIGH);
   int atr_handle = iATR(_Symbol, PERIOD_M5, 14);

   double rsi_buf[1], macd_main[1], macd_sig[1], stoch_k[1], stoch_d[1], atr_buf[1];
   if(CopyBuffer(rsi_handle, 0, 0, 1, rsi_buf) != 1) return;
   if(CopyBuffer(macd_handle, 0, 0, 1, macd_main) != 1) return;
   if(CopyBuffer(macd_handle, 1, 0, 1, macd_sig) != 1) return;
   if(CopyBuffer(stoch_handle, 0, 0, 1, stoch_k) != 1) return;
   if(CopyBuffer(stoch_handle, 1, 0, 1, stoch_d) != 1) return;
   if(CopyBuffer(atr_handle, 0, 0, 1, atr_buf) != 1) return;

   MqlDateTime dt; TimeToStruct(time_current[0], dt);
   int hour = dt.hour;

   // JSON
   string json = StringFormat(
      "{\"features\": [%.5f, %.5f, %.5f, %.5f, %.5f, %.5f, %d]}",
      rsi_buf[0], macd_main[0], macd_sig[0], stoch_k[0], stoch_d[0], atr_buf[0], hour
   );

   // HTTP POST
   string headers = "Content-Type: application/json\r\n";
   char post_data[]; StringToCharArray(json, post_data, 0, WHOLE_ARRAY, CP_UTF8);
   char result[]; string result_headers;

   Print("Надсилаємо запит до Python: ", json);
   int res = http.Post(SERVER_URL, headers, post_data, result, result_headers, 5000);

   if(res != 200)
   {
      Print("HTTP ПОМИЛКА: ", res, " | Помилка: ", http.GetLastError());
      return;
   }

   string response = CharArrayToString(result, 0, WHOLE_ARRAY, CP_UTF8);
   Print("Отримано: ", response);

   // ПАРСИНГ JSON
   double buy = 0, sell = 0, hold = 0;
   if(!ParseJson(response, buy, sell, hold))
   {
      Print("ПОМИЛКА парсингу JSON");
      return;
   }

   Print("Buy: ", DoubleToString(buy, 4), " | Sell: ", DoubleToString(sell, 4), " | Hold: ", DoubleToString(hold, 4));

   // ТОРГІВЛЯ
   trade.SetExpertMagicNumber(Magic);
   trade.SetDeviationInPoints(Slippage);

   if(PositionsTotal() == 0)
   {
      if(buy > 0.6)  { trade.Buy(LotSize, _Symbol); Print("ВІДКРИТО BUY"); }
      if(sell > 0.6) { trade.Sell(LotSize, _Symbol); Print("ВІДКРИТО SELL"); }
   }
}

//+------------------------------------------------------------------+
bool ParseJson(string json, double &buy, double &sell, double &hold)
{
   int p1 = StringFind(json, "\"buy\":");
   int p2 = StringFind(json, "\"sell\":");
   int p3 = StringFind(json, "\"hold\":");

   if(p1 == -1 || p2 == -1 || p3 == -1) return false;

   buy  = StrToDouble(StringSubstr(json, p1 + 6, 10));
   sell = StrToDouble(StringSubstr(json, p2 + 7, 10));
   hold = StrToDouble(StringSubstr(json, p3 + 7, 10));

   return true;
}
