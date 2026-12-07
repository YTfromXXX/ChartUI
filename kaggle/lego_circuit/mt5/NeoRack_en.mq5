//+------------------------------------------------------------------+
//| NeoRack (English build)                                      |
//| DRAFT: generated from NeoRack.mq5.template by make_mql.py.        |
//| NOT COMPILED OR TESTED in MetaEditor yet. Not trading advice.     |
//| Reads MT5 built-in indicators through handles; draws only.        |
//| It places no orders and calls no trading functions.               |
//+------------------------------------------------------------------+
#property copyright "NEO rack toy (draft)"
#property version   "0.10"
#property description "Toy rack of six indicators on the permanent Y axis (-1..+1). Draft, not compiled or tested. Not trading advice."
#property indicator_separate_window
#property indicator_buffers 3
#property indicator_plots   2
// the permanent Y axis: fixed, never autoscaled
#property indicator_minimum -1.2
#property indicator_maximum  1.2
#property indicator_level1  -1.0
#property indicator_level2   0.0
#property indicator_level3   1.0
#property indicator_label1  "Rack score"
#property indicator_type1   DRAW_LINE
#property indicator_color1  clrDarkOrange
#property indicator_width1  2
#property indicator_label2  "High-probability state"
#property indicator_type2   DRAW_HISTOGRAM
#property indicator_color2  clrMediumOrchid
#property indicator_width2  3

enum ENUM_NEO_RULE { NEO_RULE_ALL = 0, NEO_RULE_MAJORITY = 1 };
enum ENUM_NEO_BB   { NEO_BB_VOTER = 0, NEO_BB_LIGHTNING = 1 };

input int            InpRotate  = 0;               // Cylinder position (0-5)
input int            InpLoaded  = 3;               // Loaded chambers (1-6)
input ENUM_NEO_RULE  InpRule    = NEO_RULE_ALL;    // Combination rule
input ENUM_NEO_BB    InpBbRole  = NEO_BB_VOTER;    // Bollinger role
input bool           InpAlert   = false;           // Lightning alert on
input int                InpEnterStreak = 4;    // Bars of agreement to enter the state
input int                InpExitMiss = 1;       // Bars of disagreement to leave the state
input int                InpMaFast = 5;         // MA fast period
input int                InpMaSlow = 20;        // MA slow period
input int                InpRsiPeriod = 14;     // RSI period (Wilder)
input double             InpRsiHi = 60.0;       // RSI upper level
input double             InpRsiLo = 40.0;       // RSI lower level
input int                InpRocPeriod = 10;     // Momentum period
input double             InpRocScale = 4.0;     // Momentum scale (percent per tanh unit)
input double             InpRocEnter = 0.25;    // Momentum signal level (0..1)
input int                InpMfiPeriod = 14;     // MFI period
input double             InpMfiHi = 60.0;       // MFI upper level
input double             InpMfiLo = 40.0;       // MFI lower level
input int                InpObvWindow = 10;     // OBV window (bars)
input double             InpObvEnter = 0.3;     // OBV signal level (0..1)
input int                InpBbPeriod = 20;      // Bollinger period
input double             InpBbDev = 2.0;        // Bollinger deviation

// chambers: 0 MA cross, 1 RSI, 2 Momentum, 3 MFI, 4 Bollinger, 5 OBV
double ScoreBuf[], StateBuf[], StreakBuf[];
int hFast = INVALID_HANDLE, hSlow = INVALID_HANDLE, hRsi = INVALID_HANDLE, hMom = INVALID_HANDLE,
    hMfi = INVALID_HANDLE, hBands = INVALID_HANDLE, hObv = INVALID_HANDLE;
datetime lastAlert = 0;

int OnInit()
  {
   SetIndexBuffer(0, ScoreBuf, INDICATOR_DATA);
   SetIndexBuffer(1, StateBuf, INDICATOR_DATA);
   SetIndexBuffer(2, StreakBuf, INDICATOR_CALCULATIONS);
   if(InpRotate < 0 || InpRotate > 5 || InpLoaded < 1 || InpLoaded > 6)
      return(INIT_PARAMETERS_INCORRECT);
   hFast  = iMA(_Symbol, _Period, InpMaFast, 0, MODE_SMA, PRICE_CLOSE);
   hSlow  = iMA(_Symbol, _Period, InpMaSlow, 0, MODE_SMA, PRICE_CLOSE);
   hRsi   = iRSI(_Symbol, _Period, InpRsiPeriod, PRICE_CLOSE);
   hMom   = iMomentum(_Symbol, _Period, InpRocPeriod, PRICE_CLOSE);
   hMfi   = iMFI(_Symbol, _Period, InpMfiPeriod, VOLUME_TICK);
   hBands = iBands(_Symbol, _Period, InpBbPeriod, 0, InpBbDev, PRICE_CLOSE);
   hObv   = iOBV(_Symbol, _Period, VOLUME_TICK);
   if(hFast == INVALID_HANDLE || hSlow == INVALID_HANDLE || hRsi == INVALID_HANDLE || hMom == INVALID_HANDLE ||
      hMfi == INVALID_HANDLE || hBands == INVALID_HANDLE || hObv == INVALID_HANDLE)
      return(INIT_FAILED);
   IndicatorSetString(INDICATOR_SHORTNAME, "NEO Rack " + IntegerToString(InpRotate) + "/" + IntegerToString(InpLoaded));
   return(INIT_SUCCEEDED);
  }

void OnDeinit(const int reason)
  {
   int h[7] = {hFast, hSlow, hRsi, hMom, hMfi, hBands, hObv};
   for(int k = 0; k < 7; k++)
      if(h[k] != INVALID_HANDLE)
         IndicatorRelease(h[k]);
  }

bool Load(const int handle, const int buffer, const int count, double &dst[])
  {
   ArraySetAsSeries(dst, false);               // index 0 = oldest bar
   return(CopyBuffer(handle, buffer, 0, count, dst) == count);
  }

int Sign3(const double v, const double hi, const double lo)
  { return(v > hi ? 1 : (v < lo ? -1 : 0)); }

int OnCalculate(const int rates_total, const int prev_calculated, const datetime &time[], const double &open[],
                const double &high[], const double &low[], const double &close[], const long &tick_volume[],
                const long &volume[], const int &spread[])
  {
   int need = MathMax(MathMax(InpMaSlow, InpBbPeriod), MathMax(InpRsiPeriod, MathMax(InpMfiPeriod, InpObvWindow))) + 2;
   if(rates_total < need)
      return(0);
   double fast[], slow[], rsi[], mom[], mfi[], up[], lo[], obv[];
   if(!Load(hFast, 0, rates_total, fast) || !Load(hSlow, 0, rates_total, slow) || !Load(hRsi, 0, rates_total, rsi) ||
      !Load(hMom, 0, rates_total, mom) || !Load(hMfi, 0, rates_total, mfi) || !Load(hBands, 1, rates_total, up) ||
      !Load(hBands, 2, rates_total, lo) || !Load(hObv, 0, rates_total, obv))
      return(0);                                // data not ready yet: try again on the next call
   // simple and slow on purpose (whole history each call); optimise after the maths is agreed
   int streak = 0, miss = 0;
   bool on = false;
   for(int i = 0; i < rates_total; i++)
     {
      int votes = 0, plus = 0, minus = 0;
      for(int j = 0; j < InpLoaded; j++)
        {
         int c = (InpRotate + j) % 6, v = 0;
         if(c == 4 && InpBbRole == NEO_BB_LIGHTNING)
            continue;                           // Bollinger only triggers lightning
         switch(c)
           {
            case 0: v = fast[i] > slow[i] ? 1 : -1; break;
            case 1: v = Sign3(rsi[i], InpRsiHi, InpRsiLo); break;
            case 2: { double r = MathTanh((mom[i] - 100.0) / InpRocScale); v = Sign3(r, InpRocEnter, -InpRocEnter); break; }
            case 3: v = Sign3(mfi[i], InpMfiHi, InpMfiLo); break;
            case 4: v = close[i] > up[i] ? 1 : (close[i] < lo[i] ? -1 : 0); break;
            case 5:
              {
               if(i >= InpObvWindow)
                 {
                  double tot = 0;
                  for(int k = i - InpObvWindow + 1; k <= i; k++)
                     tot += (double)tick_volume[k];
                  double r = tot > 0 ? (obv[i] - obv[i - InpObvWindow]) / tot : 0.0;
                  v = Sign3(r, InpObvEnter, -InpObvEnter);
                 }
               break;
              }
           }
         votes++;
         if(v > 0) plus++;
         else
            if(v < 0) minus++;
        }
      double score = votes > 0 ? (double)(plus - minus) / votes : 0.0;
      bool agree = false;
      if(votes > 0)
        {
         if(InpRule == NEO_RULE_ALL)
            agree = (plus == votes || minus == votes);
         else
            agree = (2 * MathMax(plus, minus) > votes);
        }
      streak = agree ? streak + 1 : 0;
      miss   = agree ? 0 : miss + 1;
      if(!on && streak >= InpEnterStreak)
         on = true;
      else
         if(on && miss >= InpExitMiss)
            on = false;
      ScoreBuf[i]  = MathMax(-1.0, MathMin(1.0, score));
      StateBuf[i]  = on ? 1.0 : 0.0;
      StreakBuf[i] = streak;
     }
   if(InpAlert && rates_total > 1)
     {
      int i = rates_total - 1;
      bool outNow = close[i] > up[i] || close[i] < lo[i];
      bool inPrev = close[i - 1] <= up[i - 1] && close[i - 1] >= lo[i - 1];
      if(outNow && inPrev && time[i] != lastAlert)
        {
         lastAlert = time[i];
         Alert("Lightning: close left the Bollinger bands: ", _Symbol, " ", EnumToString(_Period));
        }
     }
   return(rates_total);
  }
