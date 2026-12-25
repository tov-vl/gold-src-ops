using System;
using System.Drawing;
using System.Drawing.Imaging;
using System.IO;
using System.Globalization;
using System.Security.Cryptography;
using System.Threading;
using GsoLab.Interaction;

namespace GsoLab.Checks
{
    internal sealed class FakeFocusPort : IFocusPort
    {
        internal bool ForegroundAccepted;
        internal bool ProviderFails;
        internal int ForegroundCalls;
        internal int ProviderCalls;
        public bool TryForeground(IntPtr window)
        {
            if (window != new IntPtr(123)) { throw new InvalidOperationException("Wrong focus target."); }
            ForegroundCalls++;
            return ForegroundAccepted;
        }
        public bool FocusOwnedElement(IntPtr window)
        {
            if (window != new IntPtr(123)) { throw new InvalidOperationException("Wrong provider target."); }
            ProviderCalls++;
            if (ProviderFails) { throw new InvalidOperationException("Provider denied focus."); }
            return true;
        }
    }

    internal static class AutonomousChecks
    {
        private static int _checks;
        private static void Require(bool condition, string reason)
        {
            _checks++;
            if (!condition) { throw new InvalidOperationException(reason); }
        }
        private static void Refused(Action action)
        {
            var refused = false;
            try { action(); }
            catch (ArgumentException) { refused = true; }
            catch (InvalidOperationException) { refused = true; }
            Require(refused, "Expected a bounded rejection.");
        }
        private static void CheckRulesBody(string language, string digest)
        {
            var other = string.Equals(language, "en", StringComparison.Ordinal) ? "ru" : "en";
            Require(RulesFrameGate.MatchesPanel("rules", language, digest, 20), "Reviewed rules and OK must match.");
            Require(!RulesFrameGate.MatchesPanel("rules", language, digest, 19), "A known body still needs OK.");
            Require(!RulesFrameGate.MatchesPanel("rules", other, digest, 20), "Rules cannot cross languages.");
            Require(!RulesFrameGate.MatchesPanel("ranks", language, digest, 20), "Rules cannot authorize another panel.");
            var changed = (digest[0] == '0' ? "1" : "0") + digest.Substring(1);
            Require(!RulesFrameGate.MatchesPanel("rules", language, changed, 20), "An unreviewed digest must fail.");
        }

        internal static void Run()
        {
            CheckRulesBody("ru", "7FBB711203E96B30136755219814B369E2BC7E521BCED8E67E8006F67DA5F505");
            CheckRulesBody("en", "98ABF91AC6295CF2ECFAA9E4313D740D025C4F9B733732502E8476BDA431AC27");
            CheckRulesBody("ru", "0BD9BE80B3631F4AFD4C0D306E3802D2D2FE12FB7377380F3E237B4BFFB3F803");
            CheckRulesBody("en", "86BA70D3F8CD84758EDCE21ED29FB58BE4FC14F3DAF85937AE54A15F4D5B12AD");
            CheckRulesBody("ru", "1D6CA1D4B456C0AD3951C42F7D1F7F7AC98B243E17617F001B33F025D1B727B3");
            CheckRulesBody("en", "7D1C6CF7343467429FD77C0AB8D136F05AA51AABC32BEE21D5B78E8CCEC587B7");
            byte[] original;
            using (var bitmap = new Bitmap(1920, 1200, PixelFormat.Format24bppRgb))
            using (var graphics = Graphics.FromImage(bitmap))
            using (var output = new MemoryStream())
            {
                graphics.Clear(Color.Black);
                using (var background = new SolidBrush(Color.FromArgb(24, 33, 43)))
                { graphics.FillRectangle(background, 350, 290, 1200, 600); }
                graphics.FillRectangle(Brushes.Gold, 500, 925, 31, 22);
                bitmap.Save(output, ImageFormat.Bmp);
                original = output.ToArray();
            }
            var body = new byte[1200 * 600 * 3];
            for (var index = 0; index < body.Length; index += 3)
            { body[index] = 43; body[index + 1] = 33; body[index + 2] = 24; }
            string expected;
            using (var algorithm = SHA256.Create())
            { expected = BitConverter.ToString(algorithm.ComputeHash(body)).Replace("-", string.Empty); }
            foreach (var language in new[] { "ru", "en" })
            {
                var result = RulesFrameGate.Analyze(original, language);
                Require(string.Equals(result.BodySha256, expected, StringComparison.Ordinal), "Body digest must cover exactly the cropped BGR pixels.");
                Require(!result.PanelMatches && !result.SceneCandidate, "Panel-colored background and button alone must not authorize input.");
            }
            var changed = (byte[])original.Clone();
            var offset = BitConverter.ToInt32(changed, 10) + ((1200 - 1 - 360) * 1920 + 360) * 3;
            changed[offset] ^= 1;
            Require(!string.Equals(RulesFrameGate.Analyze(changed, "ru").BodySha256, expected, StringComparison.Ordinal), "One changed body pixel must change the digest.");
            using (var bitmap = new Bitmap(1920, 1200, PixelFormat.Format24bppRgb))
            using (var output = new MemoryStream())
            {
                for (var y = 300; y < 880; y += 20)
                { for (var x = 360; x < 1540; x += 20) { bitmap.SetPixel(x, y, Color.FromArgb(x % 256, y % 256, (x + y) % 256)); } }
                bitmap.Save(output, ImageFormat.Bmp);
                var scene = RulesFrameGate.Analyze(output.ToArray(), "en");
                Require(scene.SceneCandidate && !scene.PanelMatches, "Scene variation is a candidate, never an input authorization.");
            }
            Refused(delegate { RulesFrameGate.Analyze(original, "de"); });
            foreach (var panel in new[] { "ranks", "profile", "topall" })
            {
                foreach (var language in new[] { "en", "ru" })
                {
                    var observation = RulesFrameGate.AnalyzePanel(original, panel, language);
                    Require(!observation.PanelMatches && !observation.SceneCandidate, "A colored panel alone cannot authorize fixed MOTD input.");
                }
                var requestedPanel = panel;
                Refused(delegate { RulesFrameGate.AnalyzePanel(original, requestedPanel, "de"); });
            }
            Refused(delegate { RulesFrameGate.AnalyzePanel(original, "guns", "en"); });
            Refused(delegate { RulesFrameGate.AnalyzePanel(original, "ranks;quit", "en"); });
            Refused(delegate { RulesFrameGate.Analyze(new byte[20], "en"); });
            var wrongSize = (byte[])original.Clone();
            Buffer.BlockCopy(BitConverter.GetBytes(1280), 0, wrongSize, 18, 4);
            Refused(delegate { RulesFrameGate.Analyze(wrongSize, "en"); });
            using (var bitmap = new Bitmap(1920, 1200, PixelFormat.Format24bppRgb))
            using (var output = new MemoryStream())
            {
                bitmap.Save(output, ImageFormat.Bmp);
                var blank = RulesFrameGate.Analyze(output.ToArray(), "en");
                Require(!blank.SceneCandidate && !blank.PanelMatches, "Flat/black captures are not gameplay.");
            }
            var focus = new FakeFocusPort { ForegroundAccepted = true };
            Require(OwnedFocus.TryFocus(focus, new IntPtr(123)) && focus.ForegroundCalls == 1 && focus.ProviderCalls == 0,
                "Already accepted activation must not call a provider.");
            focus = new FakeFocusPort();
            Require(OwnedFocus.TryFocus(focus, new IntPtr(123)) && focus.ForegroundCalls == 1 && focus.ProviderCalls == 1,
                "Only one provider call after foreground denial.");
            focus = new FakeFocusPort { ProviderFails = true };
            var denied = focus;
            Refused(delegate { OwnedFocus.TryFocus(denied, new IntPtr(123)); });
            Require(focus.ForegroundCalls == 1 && focus.ProviderCalls == 1, "Denied focus has no retries.");
            foreach (var handle in new[] { IntPtr.Zero, new IntPtr(-1), new IntPtr(0xffff) })
            {
                var invalid = handle;
                focus = new FakeFocusPort();
                var port = focus;
                Refused(delegate { OwnedFocus.TryFocus(port, invalid); });
                Require(focus.ForegroundCalls == 0 && focus.ProviderCalls == 0, "Special HWND must never reach native focus.");
            }
            Require(BoundedFocus.Invoke(delegate { }, 1000), "A completed inert provider operation must return.");
            Refused(delegate { BoundedFocus.Invoke(delegate { throw new InvalidOperationException("Mock provider failure."); }, 1000); });
            Require(!BoundedFocus.Invoke(delegate { Thread.Sleep(100); }, 1), "A hung provider must stop waiting without retry.");
            Refused(delegate { BoundedFocus.Invoke(delegate { }, 2001); });
            Console.WriteLine("Autonomous frame and focus checks passed: " + _checks.ToString(CultureInfo.InvariantCulture) + ". Synthetic pixels only; no native input or focus calls.");
        }
    }
}
