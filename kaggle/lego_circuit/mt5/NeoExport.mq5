//+------------------------------------------------------------------+
//| NeoExport: dump bars and MT5 built-in indicator values to CSV     |
//| DRAFT: NOT COMPILED OR TESTED in MetaEditor yet.                  |
//| A script (run once from the Navigator), not an indicator.         |
//| It reads data and writes one file; it places no orders.           |
//| Compare the CSV with compare_export.py.                           |
//+------------------------------------------------------------------+
#property copyright "NEO rack toy (draft)"
#property version   "0.10"
#property script_show_inputs

input int    InpBars       = 500;   // Bars to export (most recent)
input int    InpMaFast     = 5;     // MA fast period
input int    InpMaSlow     = 20;    // MA slow period
input int    InpRsiPeriod  = 14;    // RSI period
input int    InpRocPeriod  = 10;    // Momentum period
input int    InpMfiPeriod  = 14;    // MFI period
input int    InpBbPeriod   = 20;    // Bollinger period
input double InpBbDev      = 2.0;   // Bollinger deviation

bool Grab(const int handle, const int buffer, const int count, double &dst[])
  {
   for(int t = 0; t < 50 && BarsCalculated(handle) < count; t++)
      Sleep(100);                              // give the terminal time to calculate
   ArraySetAsSeries(dst, false);               // index 0 = oldest bar
   return(CopyBuffer(handle, buffer, 0, count, dst) == count);
  }

void OnStart()
  {
   int n = MathMax(100, InpBars);
   int hFast = iMA(_Symbol, _Period, InpMaFast, 0, MODE_SMA, PRICE_CLOSE);
   int hSlow = iMA(_Symbol, _Period, InpMaSlow, 0, MODE_SMA, PRICE_CLOSE);
   int hRsi  = iRSI(_Symbol, _Period, InpRsiPeriod, PRICE_CLOSE);
   int hMom  = iMomentum(_Symbol, _Period, InpRocPeriod, PRICE_CLOSE);
   int hMfi  = iMFI(_Symbol, _Period, InpMfiPeriod, VOLUME_TICK);
   int hBb   = iBands(_Symbol, _Period, InpBbPeriod, 0, InpBbDev, PRICE_CLOSE);
   int hObv  = iOBV(_Symbol, _Period, VOLUME_TICK);
   if(hFast == INVALID_HANDLE || hSlow == INVALID_HANDLE || hRsi == INVALID_HANDLE || hMom == INVALID_HANDLE ||
      hMfi == INVALID_HANDLE || hBb == INVALID_HANDLE || hObv == INVALID_HANDLE)
     { Print("NeoExport: could not create an indicator handle"); return; }
   MqlRates rates[];
   ArraySetAsSeries(rates, false);
   if(CopyRates(_Symbol, _Period, 0, n, rates) != n)
     { Print("NeoExport: not enough bars"); return; }
   double fast[], slow[], rsi[], mom[], mfi[], mid[], up[], lo[], obv[];
   if(!Grab(hFast, 0, n, fast) || !Grab(hSlow, 0, n, slow) || !Grab(hRsi, 0, n, rsi) || !Grab(hMom, 0, n, mom) ||
      !Grab(hMfi, 0, n, mfi) || !Grab(hBb, 0, n, mid) || !Grab(hBb, 1, n, up) || !Grab(hBb, 2, n, lo) || !Grab(hObv, 0, n, obv))
     { Print("NeoExport: indicator data not ready, run it again"); return; }
   string name = "neo_export_" + _Symbol + "_" + EnumToString(_Period) + ".csv";
   int f = FileOpen(name, FILE_WRITE | FILE_CSV | FILE_ANSI, ',');
   if(f == INVALID_HANDLE) { Print("NeoExport: cannot open ", name); return; }
   FileWrite(f, "time", "open", "high", "low", "close", "tick_volume", "ma_fast", "ma_slow", "rsi", "momentum", "mfi",
             "bb_mid", "bb_up", "bb_lo", "obv");
   for(int i = 0; i < n; i++)
      FileWrite(f, (string)(long)rates[i].time, DoubleToString(rates[i].open, 8), DoubleToString(rates[i].high, 8),
                DoubleToString(rates[i].low, 8), DoubleToString(rates[i].close, 8), (string)rates[i].tick_volume,
                DoubleToString(fast[i], 8), DoubleToString(slow[i], 8), DoubleToString(rsi[i], 8), DoubleToString(mom[i], 8),
                DoubleToString(mfi[i], 8), DoubleToString(mid[i], 8), DoubleToString(up[i], 8), DoubleToString(lo[i], 8),
                DoubleToString(obv[i], 8));
   FileClose(f);
   int h[7] = {hFast, hSlow, hRsi, hMom, hMfi, hBb, hObv};
   for(int k = 0; k < 7; k++)
      IndicatorRelease(h[k]);
   Print("NeoExport: wrote ", n, " bars to MQL5\\Files\\", name);
  }
