//+------------------------------------------------------------------+
//| NeoRussian6.mq5                                                  |
//| Neo-Circuit CRN × PinkPop × MillWatch-12 × HDNABrowser          |
//| 6-slot Russian indicator for MetaTrader 5                        |
//|                                                                  |
//| ChartUI / YTfromXXX  — 2026                                      |
//|                                                                  |
//| COMPILE:  Open in MetaEditor (Tools → MetaEditor), press F7.    |
//| DEPLOY:   Copy .ex5 to MQL5/Indicators/ in MT5 data folder.     |
//|                                                                  |
//| BRIDGE:   Start neo_bridge_server.py BEFORE attaching indicator. |
//|           DryRun=true lets you run without the Python server.    |
//|                                                                  |
//| WEBREQ:   MT5 → Tools → Options → Expert Advisors →             |
//|           Allow WebRequest → add http://127.0.0.1:7618          |
//+------------------------------------------------------------------+
#property copyright  "ChartUI / YTfromXXX"
#property link       "https://github.com/YTfromXXX/ChartUI"
#property version    "1.00"
#property description "Neo-Circuit CRN 6-slot Russian indicator\n" \
                      "PinkPop weapon icons / MillWatch-12 / HDNABrowser\n" \
                      "Connect: neo_bridge_server.py on port 7618"

#property indicator_separate_window
#property indicator_minimum  0.880
#property indicator_maximum  1.010
#property indicator_buffers  7
#property indicator_plots    7
#property indicator_levels   2
#property indicator_levelvalue  0, 0.928179
#property indicator_levelcolor  0, clrDimGray
#property indicator_levelstyle  0, STYLE_DOT
#property indicator_levelvalue  1, 0.930391
#property indicator_levelcolor  1, C'57,255,20'
#property indicator_levelstyle  1, STYLE_DOT

#include "NeoRussian6.mqh"

//─── Inputs ──────────────────────────────────────────────────────────
input string   InpBridgeURL = "http://127.0.0.1:7618";          // Bridge server URL
input string   InpApiKey    = "neocrn-ab6af36f-70a06261-9a8e9e35-606b4402"; // API key
input int      InpTimeoutMs = 3000;                              // HTTP timeout ms
input bool     InpDryRun    = true;                              // Dry-run (no server)
input bool     InpShowMW12  = true;                              // Show MillWatch-12 ring
input bool     InpShowHDNA  = true;                              // Show HDNABrowser legend
input bool     InpAutoOrder = false;                             // Auto-send hot-slot to bridge
input double   InpLotSize   = 0.01;                             // Lot size for auto-order

//─── Indicator buffers ───────────────────────────────────────────────
double BufSprout[];     // 0 — BOTANICAL:CRN:sprout
double BufBlossom[];    // 1 — BOTANICAL:CRN:blossom
double BufBloom[];      // 2 — BOTANICAL:CRN:bloom
double BufCure256[];    // 3 — BOTANICAL:CRN:cure256  (QuEra Aquila)
double BufIBMQ[];       // 4 — Neo-Circuit:CRN:ibm_quantum
double BufLocalAer[];   // 5 — Neo-Circuit:CRN:local_aer
double BufHot[];        // 6 — Active/hot slot highlight

//─── Runtime state ───────────────────────────────────────────────────
int    g_last_bar    = -1;
long   g_tick_count  = 0;
int    g_hot_slot    = CRN_BLOSSOM;    // default hot = blossom
bool   g_server_ok   = false;
int    g_subwindow   = -1;

double g_slot[NEO_SLOTS];
double g_mente       = MENTE_BASE;
double g_amagi       = 0.820;
int    g_mw_active[] = {0, 3, 6, 9};  // 四天王 positions

//+------------------------------------------------------------------+
//| OnInit                                                           |
//+------------------------------------------------------------------+
int OnInit()
  {
   // ── Buffer registration ──────────────────────────────────────────
   SetIndexBuffer(0, BufSprout,   INDICATOR_DATA);
   SetIndexBuffer(1, BufBlossom,  INDICATOR_DATA);
   SetIndexBuffer(2, BufBloom,    INDICATOR_DATA);
   SetIndexBuffer(3, BufCure256,  INDICATOR_DATA);
   SetIndexBuffer(4, BufIBMQ,     INDICATOR_DATA);
   SetIndexBuffer(5, BufLocalAer, INDICATOR_DATA);
   SetIndexBuffer(6, BufHot,      INDICATOR_DATA);

   // ── Plot styles ──────────────────────────────────────────────────
   for(int s = 0; s < NEO_SLOTS; s++)
     {
      PlotIndexSetInteger(s, PLOT_DRAW_TYPE,   DRAW_LINE);
      PlotIndexSetInteger(s, PLOT_LINE_STYLE,  s < 3 ? STYLE_SOLID : STYLE_DOT);
      PlotIndexSetInteger(s, PLOT_LINE_WIDTH,  s == CRN_BLOSSOM ? 2 : 1);
      PlotIndexSetInteger(s, PLOT_LINE_COLOR,  SLOT_COLORS[s]);
      PlotIndexSetString (s, PLOT_LABEL,
                          WEAPON_ICONS[s] + " " + SLOT_LABELS[s]);
      PlotIndexSetDouble (s, PLOT_EMPTY_VALUE, 0.0);
     }

   // Hot slot — orange dashed overlay
   PlotIndexSetInteger(6, PLOT_DRAW_TYPE,   DRAW_LINE);
   PlotIndexSetInteger(6, PLOT_LINE_STYLE,  STYLE_DASH);
   PlotIndexSetInteger(6, PLOT_LINE_WIDTH,  3);
   PlotIndexSetInteger(6, PLOT_LINE_COLOR,  C'255,165,0');
   PlotIndexSetString (6, PLOT_LABEL,       ">> HOT-SLOT");
   PlotIndexSetDouble (6, PLOT_EMPTY_VALUE, 0.0);

   // ── Indicator short name ─────────────────────────────────────────
   string mode = InpDryRun ? "DRY" : "LIVE";
   IndicatorSetString(INDICATOR_SHORTNAME,
                      StringFormat("NeoRussian6 v%s | %s", NEO_VERSION, mode));

   // ── Seed dry-run values ──────────────────────────────────────────
   _LoadDryRunDefaults();

   Print("NeoRussian6 | v", NEO_VERSION,
         " | DryRun=", InpDryRun,
         " | Bridge=", InpBridgeURL,
         " | Built=", NEO_BUILD_DATE);

   return INIT_SUCCEEDED;
  }

//+------------------------------------------------------------------+
//| OnDeinit                                                         |
//+------------------------------------------------------------------+
void OnDeinit(const int reason)
  {
   ObjectsDeleteAll(0, PREFIX);
   Comment("");
  }

//+------------------------------------------------------------------+
//| OnCalculate                                                      |
//+------------------------------------------------------------------+
int OnCalculate(const int rates_total,
                const int prev_calculated,
                const datetime &time[],
                const double   &open[],
                const double   &high[],
                const double   &low[],
                const double   &close[],
                const long     &tick_volume[],
                const long     &volume[],
                const int      &spread[])
  {
   if(rates_total < 2) return 0;

   // ── Lazy subwindow lookup ────────────────────────────────────────
   if(g_subwindow < 0)
     {
      g_subwindow = ChartWindowFind(0, "NeoRussian6 v" + NEO_VERSION +
                                    " | " + (InpDryRun ? "DRY" : "LIVE"));
      if(g_subwindow >= 0)
         _CreateLabels();
     }

   // ── Fetch signals once per new bar ───────────────────────────────
   int cur_bar = (int)(TimeCurrent() / PeriodSeconds(PERIOD_CURRENT));
   if(cur_bar != g_last_bar)
     {
      _FetchSignals();
      g_tick_count++;
      // Russian roulette: rotate hot slot each tick, skip empty (0.0)
      _RotateHotSlot();
      g_last_bar = cur_bar;
      _UpdateLabels();
      _UpdateComment();

      // Auto-order if enabled and hot slot is live
      if(InpAutoOrder && g_slot[g_hot_slot] > 0.0 && !InpDryRun)
         _SendOrderToBridge();
     }

   // ── Fill all buffers ─────────────────────────────────────────────
   int start = (prev_calculated > 1) ? prev_calculated - 1 : 0;
   for(int i = start; i < rates_total; i++)
     {
      BufSprout[i]   = g_slot[0];
      BufBlossom[i]  = g_slot[1];
      BufBloom[i]    = g_slot[2];
      BufCure256[i]  = (g_slot[3] > 0.0) ? g_slot[3] : EMPTY_VALUE;
      BufIBMQ[i]     = (g_slot[4] > 0.0) ? g_slot[4] : EMPTY_VALUE;
      BufLocalAer[i] = (g_slot[5] > 0.0) ? g_slot[5] : EMPTY_VALUE;
      BufHot[i]      = (g_slot[g_hot_slot] > 0.0)
                          ? g_slot[g_hot_slot] + 0.004
                          : EMPTY_VALUE;
     }

   return rates_total;
  }

//+------------------------------------------------------------------+
//| _LoadDryRunDefaults                                              |
//+------------------------------------------------------------------+
void _LoadDryRunDefaults()
  {
   g_slot[CRN_SPROUT]    = 0.930391;   // accelerator step A
   g_slot[CRN_BLOSSOM]   = 0.928179;   // 10-min benchmark
   g_slot[CRN_BLOOM]     = 0.927500;   // estimated
   g_slot[CRN_CURE256]   = 0.0;        // not connected
   g_slot[CRN_IBM_Q]     = 0.0;        // not connected
   g_slot[CRN_LOCAL_AER] = 0.925000;   // aer sim estimate
   g_mente               = MENTE_BASE;
   g_amagi               = 0.820;
  }

//+------------------------------------------------------------------+
//| _RotateHotSlot — Russian roulette chamber rotation               |
//+------------------------------------------------------------------+
void _RotateHotSlot()
  {
   // Advance one slot per tick; skip empty chambers (slot == 0)
   int next = g_hot_slot;
   for(int attempt = 0; attempt < NEO_SLOTS; attempt++)
     {
      next = (next + 1) % NEO_SLOTS;
      if(g_slot[next] > 0.0) break;  // found a live chamber
     }
   g_hot_slot = next;
  }

//+------------------------------------------------------------------+
//| _FetchSignals                                                    |
//+------------------------------------------------------------------+
void _FetchSignals()
  {
   if(InpDryRun)
     {
      _LoadDryRunDefaults();
      g_server_ok = false;
      return;
     }

   string url = InpBridgeURL + "/neo/signal"
                + "?symbol="  + _Symbol
                + "&tf="      + (string)PeriodSeconds(PERIOD_CURRENT)
                + "&api_key=" + InpApiKey;

   char req[]; char res[]; string headers;
   ArrayResize(req, 0);

   int code = WebRequest("GET", url, "", InpTimeoutMs, req, res, headers);
   if(code == 200)
     {
      _ParseJSON(CharArrayToString(res));
      g_server_ok = true;
     }
   else
     {
      Print("NeoRussian6: bridge HTTP=", code, " — keeping last values");
      g_server_ok = false;
     }
  }

//+------------------------------------------------------------------+
//| _ParseJSON — fast path for bridge response                       |
//| Expected: {"slots":[s0,s1,s2,s3,s4,s5],"hot":1,                 |
//|            "mente":2.2882456,"amagi":0.820}                      |
//+------------------------------------------------------------------+
void _ParseJSON(const string &json)
  {
   int p, q;

   // slots array
   p = StringFind(json, "\"slots\":[");
   if(p >= 0)
     {
      p += 9;
      for(int s = 0; s < NEO_SLOTS; s++)
        {
         q = StringFind(json, (s < NEO_SLOTS - 1) ? "," : "]", p);
         if(q < 0) break;
         g_slot[s] = StringToDouble(StringSubstr(json, p, q - p));
         p = q + 1;
        }
     }

   // hot
   p = StringFind(json, "\"hot\":");
   if(p >= 0)
     {
      g_hot_slot = (int)StringToInteger(StringSubstr(json, p + 6, 2));
      g_hot_slot = MathMax(0, MathMin(NEO_SLOTS - 1, g_hot_slot));
     }

   // mente
   p = StringFind(json, "\"mente\":");
   if(p >= 0)
      g_mente = StringToDouble(StringSubstr(json, p + 8, 14));

   // amagi
   p = StringFind(json, "\"amagi\":");
   if(p >= 0)
      g_amagi = StringToDouble(StringSubstr(json, p + 8, 10));
  }

//+------------------------------------------------------------------+
//| _SendOrderToBridge — POST hot-slot signal as market order        |
//+------------------------------------------------------------------+
void _SendOrderToBridge()
  {
   double mod = g_slot[g_hot_slot];
   // Simple signal: mod > MENTE_MOD_AVG → LONG, else SHORT
   string action = (mod >= MENTE_MOD_AVG) ? "LONG" : "SHORT";

   string body = StringFormat(
      "{\"symbol\":\"%s\",\"action\":\"%s\",\"lot_size\":%.2f,"
      "\"crn_slot\":%d,\"mod\":%.6f,\"api_key\":\"%s\"}",
      _Symbol, action, InpLotSize, g_hot_slot, mod, InpApiKey);

   char req[]; char res[]; string headers;
   StringToCharArray(body, req, 0, StringLen(body));

   string url = InpBridgeURL + "/neo/order";
   int code = WebRequest("POST", url,
                         "Content-Type: application/json\r\n",
                         InpTimeoutMs, req, res, headers);
   if(code == 200)
      Print("NeoRussian6: order sent slot=", g_hot_slot,
            " action=", action, " mod=", mod);
   else
      Print("NeoRussian6: order failed HTTP=", code);
  }

//+------------------------------------------------------------------+
//| _CreateLabels                                                    |
//+------------------------------------------------------------------+
void _CreateLabels()
  {
   if(g_subwindow < 0) return;

   // CRN slot labels — upper right of subwindow
   for(int s = 0; s < NEO_SLOTS; s++)
     {
      string n = PREFIX + "slot" + (string)s;
      if(ObjectFind(0, n) < 0)
         ObjectCreate(0, n, OBJ_LABEL, g_subwindow, 0, 0);
      ObjectSetInteger(0, n, OBJPROP_CORNER,    CORNER_RIGHT_UPPER);
      ObjectSetInteger(0, n, OBJPROP_XDISTANCE, 180);
      ObjectSetInteger(0, n, OBJPROP_YDISTANCE, 14 + s * 15);
      ObjectSetInteger(0, n, OBJPROP_FONTSIZE,  8);
      ObjectSetString (0, n, OBJPROP_FONT,      "Consolas");
      ObjectSetInteger(0, n, OBJPROP_BACK,      false);
     }

   // MillWatch-12 ring — upper left of subwindow
   if(InpShowMW12)
      for(int m = 0; m < MILWATCH_COUNT; m++)
        {
         string n = PREFIX + "mw" + (string)m;
         if(ObjectFind(0, n) < 0)
            ObjectCreate(0, n, OBJ_LABEL, g_subwindow, 0, 0);
         ObjectSetInteger(0, n, OBJPROP_CORNER,    CORNER_LEFT_UPPER);
         ObjectSetInteger(0, n, OBJPROP_XDISTANCE, 6);
         ObjectSetInteger(0, n, OBJPROP_YDISTANCE, 14 + m * 12);
         ObjectSetInteger(0, n, OBJPROP_FONTSIZE,  7);
         ObjectSetString (0, n, OBJPROP_FONT,      "Consolas");
         ObjectSetInteger(0, n, OBJPROP_BACK,      false);
        }

   // HDNABrowser legend — lower left
   if(InpShowHDNA)
      for(int h = 0; h < 3; h++)
        {
         string n = PREFIX + "hdna" + (string)h;
         if(ObjectFind(0, n) < 0)
            ObjectCreate(0, n, OBJ_LABEL, g_subwindow, 0, 0);
         ObjectSetInteger(0, n, OBJPROP_CORNER,    CORNER_LEFT_LOWER);
         ObjectSetInteger(0, n, OBJPROP_XDISTANCE, 6);
         ObjectSetInteger(0, n, OBJPROP_YDISTANCE, 10 + h * 12);
         ObjectSetInteger(0, n, OBJPROP_FONTSIZE,  7);
         ObjectSetString (0, n, OBJPROP_FONT,      "Consolas");
        }

   // Status label — lower right
   string sn = PREFIX + "status";
   if(ObjectFind(0, sn) < 0)
      ObjectCreate(0, sn, OBJ_LABEL, g_subwindow, 0, 0);
   ObjectSetInteger(0, sn, OBJPROP_CORNER,    CORNER_RIGHT_LOWER);
   ObjectSetInteger(0, sn, OBJPROP_XDISTANCE, 6);
   ObjectSetInteger(0, sn, OBJPROP_YDISTANCE, 10);
   ObjectSetInteger(0, sn, OBJPROP_FONTSIZE,  7);
   ObjectSetString (0, sn, OBJPROP_FONT,      "Consolas");
   ObjectSetInteger(0, sn, OBJPROP_COLOR,     clrDimGray);
  }

//+------------------------------------------------------------------+
//| _UpdateLabels                                                    |
//+------------------------------------------------------------------+
void _UpdateLabels()
  {
   if(g_subwindow < 0) return;

   color hot_col = C'255,165,0';

   // CRN slot labels
   for(int s = 0; s < NEO_SLOTS; s++)
     {
      string n = PREFIX + "slot" + (string)s;
      if(ObjectFind(0, n) < 0) continue;

      bool   is_hot = (s == g_hot_slot);
      color  c      = is_hot ? hot_col : SLOT_COLORS[s];
      string val    = (g_slot[s] > 0.0)
                         ? DoubleToString(g_slot[s], 6)
                         : "------";
      string bullet = is_hot ? "> " : "  ";
      string icon   = WEAPON_ICONS[s];
      string lbl    = bullet + icon + " " + SLOT_LABELS[s]
                      + StringFormat("  %s", val);

      ObjectSetString (0, n, OBJPROP_TEXT,  lbl);
      ObjectSetInteger(0, n, OBJPROP_COLOR, c);
     }

   // MillWatch-12
   if(InpShowMW12)
      for(int m = 0; m < MILWATCH_COUNT; m++)
        {
         string n = PREFIX + "mw" + (string)m;
         if(ObjectFind(0, n) < 0) continue;

         bool   is_king = (m == 0 || m == 3 || m == 6 || m == 9);
         bool   is_hot_mw = (m == g_hot_slot * 2);  // map slot→gear
         string sym = is_king ? "\u25C6" : "\u25C7";   // ◆ or ◇
         color  mc  = is_king ? NEON_COLORS[m] : C'60,60,60';
         if(is_hot_mw) mc = hot_col;

         ObjectSetString (0, n, OBJPROP_TEXT,
                          StringFormat("%s %2d", sym, m));
         ObjectSetInteger(0, n, OBJPROP_COLOR, mc);
        }

   // HDNABrowser node legend
   if(InpShowHDNA)
     {
      string hdna_labels[] = {
         "SC  " + DoubleToString(g_slot[CRN_SPROUT],  4) + " / " +
                  DoubleToString(g_slot[CRN_BLOSSOM], 4),
         "GR  " + DoubleToString(g_slot[CRN_BLOOM],   4),
         "KI  AMAGI=" + DoubleToString(g_amagi, 3)
      };
      color hdna_colors[] = {C'126,232,250', C'192,132,252', C'251,146,60'};
      for(int h = 0; h < 3; h++)
        {
         string n = PREFIX + "hdna" + (string)h;
         if(ObjectFind(0, n) < 0) continue;
         ObjectSetString (0, n, OBJPROP_TEXT,  hdna_labels[h]);
         ObjectSetInteger(0, n, OBJPROP_COLOR, hdna_colors[h]);
        }
     }

   // Status line
   string sn = PREFIX + "status";
   if(ObjectFind(0, sn) >= 0)
      ObjectSetString(0, sn, OBJPROP_TEXT,
                      StringFormat("MENTE=%.4f | tick=%d | %s | v%s",
                                   g_mente, (int)g_tick_count,
                                   g_server_ok ? "LIVE" : "DRY",
                                   NEO_VERSION));
  }

//+------------------------------------------------------------------+
//| _UpdateComment — chart top-left summary                          |
//+------------------------------------------------------------------+
void _UpdateComment()
  {
   int live = 0;
   for(int s = 0; s < NEO_SLOTS; s++)
      if(g_slot[s] > 0.0) live++;

   Comment(StringFormat(
      "NeoRussian6 v%s\n"
      "HOT:  %s %s  mod=%.6f\n"
      "LIVE: %d/%d chambers\n"
      "MENTE: %.7f  AMAGI: %.3f\n"
      "tick: %d  server: %s",
      NEO_VERSION,
      WEAPON_ICONS[g_hot_slot], SLOT_LABELS[g_hot_slot], g_slot[g_hot_slot],
      live, NEO_SLOTS,
      g_mente, g_amagi,
      (int)g_tick_count,
      g_server_ok ? "LIVE" : "DRY-RUN"
   ));
  }
//+------------------------------------------------------------------+
