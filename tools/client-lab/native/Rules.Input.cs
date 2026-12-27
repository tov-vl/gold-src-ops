using System;
using System.Collections.Generic;
using System.Security.Cryptography;
using System.ComponentModel;
using System.Diagnostics;
using System.Drawing;
using System.Drawing.Imaging;
using System.IO;
using System.Runtime.InteropServices;
using System.Text.RegularExpressions;
using System.Threading;
using NativeFileTime = System.Runtime.InteropServices.ComTypes.FILETIME;
using System.Security.Principal;
using Microsoft.Win32.SafeHandles;

namespace GsoLab.Interaction
{
    public sealed class ProcessOwnerObservation
    {
        internal ProcessOwnerObservation(string code, int? nativeError = null)
        {
            Code = code;
            NativeError = nativeError;
        }

        public string Code { get; private set; }
        public int? NativeError { get; private set; }
    }

    public static class ProcessTokenOwner
    {
        private const uint Synchronize = 0x100000;
        private const uint TokenQuery = 0x0008;
        private const int TokenUser = 1;
        private const int InsufficientBuffer = 122;
        private const uint WaitObject0 = 0;
        private const uint WaitTimeout = 258;

        public static ProcessOwnerObservation Check(int processId, long startedUtcTicks, string expectedSid)
        {
            using (var process = NativeMethods.OpenProcess(NativeMethods.ProcessQueryLimitedInformation | Synchronize, inherit: false, processId: processId))
            {
                if (process.IsInvalid)
                {
                    return new ProcessOwnerObservation("game_process_open_failed", Marshal.GetLastWin32Error());
                }

                // Use the same process handle for the start identity and the token.
                NativeFileTime created, exited, kernel, user;
                if (!NativeMethods.GetProcessTimes(process, out created, out exited, out kernel, out user))
                {
                    return new ProcessOwnerObservation("game_process_time_query_failed", Marshal.GetLastWin32Error());
                }

                var creationTime = ((long)created.dwHighDateTime << 32) | (uint)created.dwLowDateTime;
                if (DateTime.FromFileTimeUtc(creationTime).Ticks != startedUtcTicks)
                {
                    return new ProcessOwnerObservation("game_identity_changed");
                }

                var owner = ReadOwner(process, expectedSid);
                if (!string.Equals(owner.Code, "verified", StringComparison.Ordinal)) { return owner; }

                switch (NativeMethods.WaitForSingleObject(process, 0))
                {
                    case WaitTimeout: return owner;
                    case WaitObject0: return new ProcessOwnerObservation("game_identity_changed");
                    default: return new ProcessOwnerObservation("game_process_state_query_failed", Marshal.GetLastWin32Error());
                }
            }
        }

        private static ProcessOwnerObservation ReadOwner(SafeProcessHandle process, string expectedSid)
        {
            SafeAccessTokenHandle token;
            var opened = NativeMethods.OpenProcessToken(process, TokenQuery, out token);
            var openError = opened ? 0 : Marshal.GetLastWin32Error();
            using (token)
            {
                if (!opened) { return new ProcessOwnerObservation("game_owner_token_open_failed", openError); }

                int bytes;
                var queried = NativeMethods.GetTokenInformation(token, TokenUser, IntPtr.Zero, 0, out bytes);
                var sizeError = queried ? 0 : Marshal.GetLastWin32Error();
                if (sizeError != InsufficientBuffer || bytes < IntPtr.Size || bytes > 4096)
                {
                    return new ProcessOwnerObservation("game_owner_token_query_failed", sizeError);
                }

                var buffer = Marshal.AllocHGlobal(bytes);
                try
                {
                    int written;
                    if (!NativeMethods.GetTokenInformation(token, TokenUser, buffer, bytes, out written))
                    {
                        return new ProcessOwnerObservation("game_owner_token_query_failed", Marshal.GetLastWin32Error());
                    }

                    if (written < IntPtr.Size || written > bytes) { return new ProcessOwnerObservation("game_owner_token_query_failed"); }

                    // TOKEN_USER begins with SID_AND_ATTRIBUTES, whose first member is PSID.
                    var sid = Marshal.ReadIntPtr(buffer);
                    if (sid == IntPtr.Zero)
                    {
                        return new ProcessOwnerObservation("game_owner_token_query_failed");
                    }

                    return new ProcessOwnerObservation(string.Equals(new SecurityIdentifier(sid).Value, expectedSid,
                        StringComparison.Ordinal) ? "verified" : "game_owner_sid_unverified");
                }
                finally
                {
                    Marshal.FreeHGlobal(buffer);
                }
            }
        }
    }

    internal sealed class WindowState
    {
        internal IntPtr Handle;
        internal bool IdentityMatches;
        internal bool Visible;
        internal bool Minimized;
        internal bool Foreground;
        internal bool DesktopUnlocked;
        internal bool SessionActive;
        internal bool PhysicalGeometry;
        internal int WindowCount;
        internal int Width;
        internal int Height;
    }

    internal interface IWindowPort
    {
        WindowState Read();
        void Post(IntPtr window, uint message, IntPtr word, IntPtr data);
        bool Activate(IntPtr window);
        void Delay(int milliseconds);
    }

    internal interface IDpiContextPort
    {
        IntPtr Set(IntPtr context);
        int LastError { get; }
    }

    internal interface IFrameCapturePort
    {
        byte[] Capture(IntPtr window, int width, int height);
    }

    internal sealed class NativeFrameCapturePort : IFrameCapturePort
    {
        public byte[] Capture(IntPtr window, int width, int height)
        {
            if (window == IntPtr.Zero || window == new IntPtr(-1) || window == new IntPtr(0xffff) || width != 1920 || height != 1200)
            {
                throw new InvalidOperationException("Only the fixed owned client window can be captured.");
            }
            using (new PhysicalDpiScope(new NativeDpiContextPort()))
            using (var bitmap = new Bitmap(width, height, PixelFormat.Format24bppRgb))
            {
                // DCX_CACHE | DCX_CLIPSIBLINGS: a releasable client DC for this HWND only.
                var source = NativeMethods.GetDCEx(window, IntPtr.Zero, 0x12);
                if (source == IntPtr.Zero) { throw new InvalidOperationException("Owned client DC is unavailable."); }
                bool released;
                try
                {
                    using (var graphics = Graphics.FromImage(bitmap))
                    {
                        var target = graphics.GetHdc();
                        try
                        {
                            if (!NativeMethods.BitBlt(target, 0, 0, width, height, source, 0, 0, 0x00cc0020))
                            {
                                throw new Win32Exception(Marshal.GetLastWin32Error(), "Owned client copy failed.");
                            }
                        }
                        finally { graphics.ReleaseHdc(target); }
                    }
                }
                finally { released = NativeMethods.ReleaseDC(window, source) != 0; }
                if (!released) { throw new InvalidOperationException("Borrowed client DC release failed."); }
                var first = bitmap.GetPixel(16, 16).ToArgb();
                var varied = false;
                for (var y = 16; y < height && !varied; y += 128)
                {
                    for (var x = 16; x < width; x += 128)
                    {
                        if (bitmap.GetPixel(x, y).ToArgb() == first) { continue; }
                        varied = true;
                        break;
                    }
                }
                if (!varied) { throw new InvalidOperationException("Owned client copy is flat or unavailable; no fallback."); }
                using (var output = new MemoryStream())
                {
                    bitmap.Save(output, ImageFormat.Bmp);
                    return output.ToArray();
                }
            }
        }
    }

    internal sealed class NativeDpiContextPort : IDpiContextPort
    {
        public IntPtr Set(IntPtr context) { return NativeMethods.SetThreadDpiAwarenessContext(context); }
        public int LastError { get { return Marshal.GetLastWin32Error(); } }
    }

    internal sealed class PhysicalDpiScope : IDisposable
    {
        private readonly IDpiContextPort _port;
        private readonly int _threadId;
        private IntPtr _previous;

        internal PhysicalDpiScope(IDpiContextPort port)
        {
            if (port == null) { throw new ArgumentNullException("port"); }
            _port = port;
            _threadId = Environment.CurrentManagedThreadId;
            _previous = port.Set(new IntPtr(-4)); // PER_MONITOR_AWARE_V2, this thread only.
            if (_previous == IntPtr.Zero) { throw new Win32Exception(port.LastError, "Physical DPI context is unavailable."); }
        }

        public void Dispose()
        {
            if (_previous == IntPtr.Zero) { return; }
            if (Environment.CurrentManagedThreadId != _threadId) { throw new InvalidOperationException("DPI context cannot be restored on a different thread."); }
            var previous = _previous;
            _previous = IntPtr.Zero; // A failed restore is not retried with an uncertain context.
            if (_port.Set(previous) == IntPtr.Zero) { throw new Win32Exception(_port.LastError, "Previous DPI context could not be restored."); }
        }
    }

    // This source also compiles in Windows PowerShell 5.1; keep C# 5 syntax.
    public sealed class GameWindow
    {
        private readonly IWindowPort _port;
        private readonly IFrameCapturePort _frames;
        private IntPtr _pinnedWindow;
        private bool _preparationUsed;

        // Bounded diagnostic projection. No titles, handles, paths or other windows are exposed.
        public string GuardCode { get; private set; }
        public bool GuardObservationComplete { get; private set; }
        public int GuardFlags { get; private set; }
        public int ClientWidth { get; private set; }
        public int ClientHeight { get; private set; }
        public int VisibleWindowCount { get; private set; }
        public int? NativeErrorCode { get; private set; }
        public bool ActivationAttempted { get; private set; }
        public bool? ActivationAccepted { get; private set; }
        public FocusObservation FocusAttempt { get; private set; }

        public GameWindow(int processId, long startedUtcTicks, string executable, int sessionId)
            : this(new NativeWindowPort(processId, startedUtcTicks, executable, sessionId)) { }

        internal GameWindow(IWindowPort port)
            : this(port, new NativeFrameCapturePort()) { }

        internal GameWindow(IWindowPort port, IFrameCapturePort frames)
        {
            if (port == null) { throw new ArgumentNullException("port"); }
            if (frames == null) { throw new ArgumentNullException("frames"); }
            _port = port;
            _frames = frames;
        }

        private IntPtr Check(bool requireForeground = true)
        {
            GuardCode = "window_observation_failed";
            GuardObservationComplete = false;
            GuardFlags = ClientWidth = ClientHeight = VisibleWindowCount = 0;
            NativeErrorCode = null;
            WindowState state;
            try { state = _port.Read(); }
            catch (Win32Exception error) { NativeErrorCode = error.NativeErrorCode; throw; }
            if (state == null)
            {
                GuardCode = "window_state_unavailable";
                throw new InvalidOperationException("Owned game window state is unavailable.");
            }
            var validHandle = state.Handle != IntPtr.Zero && state.Handle != new IntPtr(-1) && state.Handle != new IntPtr(0xffff);
            GuardObservationComplete = true;
            GuardFlags = (state.IdentityMatches ? 1 : 0) | (state.Visible ? 2 : 0) | (state.Minimized ? 4 : 0) |
                (state.Foreground ? 8 : 0) | (state.DesktopUnlocked ? 16 : 0) | (state.SessionActive ? 32 : 0) | (validHandle ? 64 : 0) | (state.PhysicalGeometry ? 128 : 0);
            ClientWidth = state.Width;
            ClientHeight = state.Height;
            VisibleWindowCount = state.WindowCount;
            GuardCode = GetGuardCode(state, validHandle, requireForeground);
            if (!string.Equals(GuardCode, "ready", StringComparison.Ordinal))
            {
                throw new InvalidOperationException("Owned game window is not ready for input.");
            }
            if (_pinnedWindow == IntPtr.Zero) { _pinnedWindow = state.Handle; }
            if (state.Handle == _pinnedWindow) { return _pinnedWindow; }
            GuardCode = "window_identity_changed";
            throw new InvalidOperationException("Game window identity changed.");
        }

        private static string GetGuardCode(WindowState state, bool validHandle, bool requireForeground)
        {
            if (!state.IdentityMatches) { return "process_identity_changed"; }
            if (state.WindowCount != 1) { return "window_count_mismatch"; }
            if (!validHandle) { return "invalid_window_handle"; }
            if (!state.Visible) { return "window_not_visible"; }
            if (state.Minimized) { return "window_minimized"; }
            if (requireForeground && !state.Foreground) { return "window_not_foreground"; }
            if (!state.DesktopUnlocked) { return "desktop_not_default"; }
            if (!state.SessionActive) { return "session_not_active"; }
            if (!state.PhysicalGeometry) { return "physical_geometry_unverified"; }
            if (state.Width != 1920 || state.Height != 1200) { return "client_size_mismatch"; }
            return "ready";
        }

        private void Post(uint message, IntPtr word, IntPtr data)
        {
            var window = Check();
            try { _port.Post(window, message, word, data); }
            catch (Win32Exception error)
            {
                GuardCode = "input_delivery_uncertain";
                NativeErrorCode = error.NativeErrorCode;
                throw;
            }
        }

        private void Key(int key, int scan, int holdMilliseconds)
        {
            var down = 1 | (scan << 16);
            var up = unchecked(down | (int)0xc0000000);
            Post(0x0100, new IntPtr(key), new IntPtr(down));
            try { _port.Delay(holdMilliseconds); }
            finally { Post(0x0101, new IntPtr(key), new IntPtr(up)); }
        }

        public void CheckReady() { Check(); }

        public byte[] CaptureFrame()
        {
            var window = Check();
            byte[] bytes;
            try { bytes = _frames.Capture(window, 1920, 1200); }
            catch (Win32Exception error) { GuardCode = "owned_frame_capture_failed"; NativeErrorCode = error.NativeErrorCode; throw; }
            catch (InvalidOperationException) { GuardCode = "owned_frame_capture_unavailable"; throw; }
            Check(); // Discard pixels if process, focus, desktop, geometry or HWND changed.
            if (bytes != null && bytes.Length >= 54 && bytes.Length <= 16 * 1024 * 1024) { return bytes; }
            GuardCode = "owned_frame_size_mismatch";
            throw new InvalidOperationException("Owned client frame size differs.");
        }

        public void PrepareOwnWindow()
        {
            if (_preparationUsed)
            {
                GuardCode = "window_preparation_already_used";
                throw new InvalidOperationException("Window preparation is one-attempt only.");
            }
            _preparationUsed = true;
            var window = Check(requireForeground: false);
            if ((GuardFlags & 8) != 0) { return; }
            ActivationAttempted = true;
            try { ActivationAccepted = _port.Activate(window); }
            catch (Win32Exception error)
            {
                GuardCode = "window_activation_failed";
                NativeErrorCode = error.NativeErrorCode;
                throw;
            }
            catch (InvalidOperationException)
            {
                GuardCode = "window_activation_unavailable";
                throw;
            }
            finally
            {
                var diagnostics = _port as IFocusDiagnosticsPort;
                FocusAttempt = diagnostics == null ? null : diagnostics.ReadFocusObservation();
            }
            // Observe delayed foreground changes without another activation request.
            for (var sample = 0; sample < 5; sample++)
            {
                _port.Delay(200);
                Check(requireForeground: false);
                if ((GuardFlags & 8) != 0) { return; }
            }
            GuardCode = ActivationAccepted.Value ? "window_not_foreground" : "window_activation_denied";
            throw new InvalidOperationException("The owned game window did not reach the foreground.");
        }

        public void ClickOk()
        {
            // The fixed 1920x1200 MOTD button must first be approved in a fresh native frame.
            ClickFixedPoint(516, 936);
        }

        public void ChooseInitialAdmissionItem()
        {
            // The first-spawn runner must verify the first menu row in the owned window.
            ClickFixedPoint(505, 316);
        }

        private void ClickFixedPoint(int x, int y)
        {
            var point = new IntPtr(x | (y << 16));
            Post(0x0200, IntPtr.Zero, point);
            _port.Delay(40);
            Post(0x0201, new IntPtr(1), point);
            try { _port.Delay(40); }
            finally { Post(0x0202, IntPtr.Zero, point); }
        }

        public void WaitForFirstSpawnWindow()
        {
            for (var sample = 0; ; sample++)
            {
                try { Check(requireForeground: false); return; }
                catch (InvalidOperationException)
                {
                    var awaitingWindow = string.Equals(GuardCode, "window_count_mismatch", StringComparison.Ordinal) && VisibleWindowCount == 0;
                    var awaitingResize = string.Equals(GuardCode, "client_size_mismatch", StringComparison.Ordinal) && ClientWidth < 1920 && ClientHeight < 1200;
                    if (sample >= 15 || (!awaitingWindow && !awaitingResize)) { throw; }
                }
                _port.Delay(200);
            }
        }

        public void MoveControls()
        {
            Key(0x53, 0x1f, 250); // S / +back, checked separately in the existing game config.
            Key(0x41, 0x1e, 250); // A / +moveleft.
        }

        public void ReopenRules()
        {
            ReopenPanel("rules");
        }

        public void ReopenPanel(string panel)
        {
            if (!string.Equals(panel, "rules", StringComparison.Ordinal) &&
                !string.Equals(panel, "ranks", StringComparison.Ordinal) &&
                !string.Equals(panel, "profile", StringComparison.Ordinal) &&
                !string.Equals(panel, "topall", StringComparison.Ordinal))
            { throw new ArgumentException("Fixed panel required.", "panel"); }
            ChatFixed(panel);
        }

        public void ReopenGuns() { ChatFixed("guns"); }

        public void OpenMapCycleMenu() { ChatFixed("maps"); }

        public void QueryMapCycleTimeLeft() { ChatFixed("timeleft"); }

        public void SelectGunsItem(string phase)
        {
            switch (phase)
            {
                case "exit-primary":
                case "exit-pistol-respawn": Key(0x30, 0x0b, 40); return;
                case "select-primary":
                case "repeat-primary": Key(0x32, 0x03, 40); return;
                case "select-pistol": Key(0x33, 0x04, 40); return;
                default: throw new ArgumentException("Fixed weapons phase required.", "phase");
            }
        }

        public void GunsSetupAction(string phase)
        {
            switch (phase)
            {
                case "open-settings": ChatFixed("settings"); return;
                case "open-languages": Key(0x32, 0x03, 40); return;
                case "language-ru": Key(0x31, 0x02, 40); return;
                case "language-en": Key(0x32, 0x03, 40); return;
                case "close-player-menu": Key(0x30, 0x0b, 40); return;
                case "ack-ru": ChatFixed("gso_lab_ready_ru"); return;
                case "ack-en": ChatFixed("gso_lab_ready_en"); return;
                default: throw new ArgumentException("Fixed weapons setup phase required.", "phase");
            }
        }

        private void ChatFixed(string panel)
        {
            Key(0x55, 0x16, 40); // U / messagemode2.
            _port.Delay(180);
            foreach (var value in "/" + panel)
            {
                Post(0x0102, new IntPtr(value), new IntPtr(1));
                _port.Delay(25);
            }
            Key(0x0d, 0x1c, 40);
        }

        public void Snapshot()
        {
            Key(0x74, 0x3f, 40); // F5 / native snapshot; no console, bind or global input.
        }
    }

    internal sealed class NativeWindowPort : IWindowPort, IFocusDiagnosticsPort
    {
        private readonly int _processId;
        private readonly long _startedUtcTicks;
        private readonly string _executable;
        private readonly int _sessionId;

        internal NativeWindowPort(int processId, long startedUtcTicks, string executable, int sessionId)
        {
            if (processId <= 0) { throw new ArgumentOutOfRangeException("processId"); }
            if (startedUtcTicks <= 0) { throw new ArgumentOutOfRangeException("startedUtcTicks"); }
            if (sessionId <= 0) { throw new ArgumentOutOfRangeException("sessionId"); }
            if (string.IsNullOrWhiteSpace(executable)) { throw new ArgumentException("Executable path required.", "executable"); }
            _processId = processId;
            _startedUtcTicks = startedUtcTicks;
            _executable = Path.GetFullPath(executable);
            _sessionId = sessionId;
        }

        public WindowState Read()
        {
            using (new PhysicalDpiScope(new NativeDpiContextPort()))
            {
                var state = new WindowState();
                using (var process = Process.GetProcessById(_processId))
                {
                    var module = process.MainModule;
                    state.IdentityMatches = module != null && process.StartTime.ToUniversalTime().Ticks == _startedUtcTicks &&
                        process.SessionId == _sessionId &&
                        string.Equals(module.FileName, _executable, StringComparison.OrdinalIgnoreCase);
                }
                NativeMethods.WindowCallback callback = delegate (IntPtr window, IntPtr unused)
                {
                    uint owner;
                    var thread = NativeMethods.GetWindowThreadProcessId(window, out owner);
                    if (thread == 0 || owner != (uint)_processId || !NativeMethods.IsWindowVisible(window)) { return true; }
                    state.WindowCount++;
                    state.Handle = window;
                    return true;
                };
                if (!NativeMethods.EnumWindows(callback, IntPtr.Zero)) { throw new Win32Exception(Marshal.GetLastWin32Error()); }
                GC.KeepAlive(callback);
                if (state.WindowCount != 1) { return state; }
                state.Visible = NativeMethods.IsWindowVisible(state.Handle);
                state.Minimized = NativeMethods.IsIconic(state.Handle);
                state.Foreground = NativeMethods.GetForegroundWindow() == state.Handle;
                NativeMethods.Rect rectangle;
                if (!NativeMethods.GetClientRect(state.Handle, out rectangle)) { throw new Win32Exception(Marshal.GetLastWin32Error()); }
                state.Width = rectangle.Right - rectangle.Left;
                state.Height = rectangle.Bottom - rectangle.Top;
                state.PhysicalGeometry = true;
                state.DesktopUnlocked = IsInputDesktopDefault();
                state.SessionActive = IsSessionActive(_sessionId);
                return state;
            }
        }

        internal static bool IsSessionActive(int sessionId)
        {
            IntPtr buffer;
            uint size;
            if (!NativeMethods.WTSQuerySessionInformationW(IntPtr.Zero, sessionId, 8, out buffer, out size)) { return false; }
            try { return size == 4 && buffer != IntPtr.Zero && Marshal.ReadInt32(buffer) == 0; }
            finally { NativeMethods.WTSFreeMemory(buffer); }
        }

        internal static bool IsInputDesktopDefault()
        {
            var desktop = NativeMethods.OpenInputDesktop(flags: 0, inherit: false, access: 1);
            if (desktop == IntPtr.Zero) { return false; }
            try
            {
                var name = new char[64];
                uint needed;
                if (!NativeMethods.GetUserObjectInformationW(desktop, 2, name, (uint)(name.Length * 2), out needed)) { return false; }
                var end = Array.IndexOf(name, value: '\0');
                return needed <= name.Length * 2 && end >= 0 && string.Equals(new string(name, 0, end), "Default", StringComparison.Ordinal);
            }
            finally { NativeMethods.CloseDesktop(desktop); }
        }

        public void Post(IntPtr window, uint message, IntPtr word, IntPtr data)
        {
            using (new PhysicalDpiScope(new NativeDpiContextPort()))
            {
                // Only GameWindow's fixed actions call this implementation.
                if (!NativeMethods.PostMessageW(window, message, word, data))
                {
                    throw new Win32Exception(Marshal.GetLastWin32Error(), "Game input was not queued; do not retry automatically.");
                }
            }
        }

        private FocusObservation _lastFocus;

        public FocusObservation ReadFocusObservation() { return _lastFocus; }

        public bool Activate(IntPtr window)
        {
            var focus = new NativeFocusPort(_processId);
            try { return OwnedFocus.TryFocus(focus, window); }
            finally { _lastFocus = focus.ReadFocusObservation(); }
        }

        public void Delay(int milliseconds) { Thread.Sleep(milliseconds); }
    }

    internal static class NativeMethods
    {
        internal const uint ProcessQueryLimitedInformation = 0x1000;

        internal static string ReadExecutablePath(SafeProcessHandle process)
        {
            var executable = new char[1024];
            var length = (uint)executable.Length;
            var found = QueryFullProcessImageNameW(process, flags: 0, executable: executable, length: ref length);
            return found && length > 0 && length <= executable.Length ? new string(executable, 0, (int)length) : null;
        }
        internal delegate bool WindowCallback(IntPtr window, IntPtr parameter);

        [DllImport("kernel32.dll", ExactSpelling = true, SetLastError = true)]
        [DefaultDllImportSearchPaths(DllImportSearchPath.System32)]
        internal static extern SafeProcessHandle OpenProcess(uint desiredAccess, [MarshalAs(UnmanagedType.Bool)] bool inherit, int processId);

        [DllImport("kernel32.dll", ExactSpelling = true, CharSet = CharSet.Unicode)]
        [DefaultDllImportSearchPaths(DllImportSearchPath.System32)]
        [return: MarshalAs(UnmanagedType.Bool)]
        internal static extern bool QueryFullProcessImageNameW(SafeProcessHandle process, uint flags, [Out] char[] executable, ref uint length);

        [DllImport("kernel32.dll", ExactSpelling = true, SetLastError = true)]
        [DefaultDllImportSearchPaths(DllImportSearchPath.System32)]
        [return: MarshalAs(UnmanagedType.Bool)]
        internal static extern bool GetProcessTimes(SafeProcessHandle process, out NativeFileTime creation, out NativeFileTime exit,
            out NativeFileTime kernel, out NativeFileTime user);

        [DllImport("kernel32.dll", ExactSpelling = true, SetLastError = true)]
        [DefaultDllImportSearchPaths(DllImportSearchPath.System32)]
        internal static extern uint WaitForSingleObject(SafeProcessHandle process, uint milliseconds);

        [DllImport("advapi32.dll", ExactSpelling = true, SetLastError = true)]
        [DefaultDllImportSearchPaths(DllImportSearchPath.System32)]
        [return: MarshalAs(UnmanagedType.Bool)]
        internal static extern bool OpenProcessToken(SafeProcessHandle process, uint desiredAccess, out SafeAccessTokenHandle token);

        [DllImport("advapi32.dll", ExactSpelling = true, SetLastError = true)]
        [DefaultDllImportSearchPaths(DllImportSearchPath.System32)]
        [return: MarshalAs(UnmanagedType.Bool)]
        internal static extern bool GetTokenInformation(SafeAccessTokenHandle token, int informationClass, IntPtr information,
            int length, out int returnedLength);

        [StructLayout(LayoutKind.Sequential)]
        internal struct Rect
        {
            public int Left;
            public int Top;
            public int Right;
            public int Bottom;
        }

        [DllImport("user32.dll", ExactSpelling = true, SetLastError = true)]
        [DefaultDllImportSearchPaths(DllImportSearchPath.System32)]
        [return: MarshalAs(UnmanagedType.Bool)]
        internal static extern bool EnumWindows(WindowCallback callback, IntPtr parameter);

        [DllImport("user32.dll", ExactSpelling = true, SetLastError = true)]
        [DefaultDllImportSearchPaths(DllImportSearchPath.System32)]
        internal static extern uint GetWindowThreadProcessId(IntPtr window, out uint processId);

        [DllImport("user32.dll", ExactSpelling = true)]
        [DefaultDllImportSearchPaths(DllImportSearchPath.System32)]
        [return: MarshalAs(UnmanagedType.Bool)]
        internal static extern bool IsWindowVisible(IntPtr window);

        [DllImport("user32.dll", ExactSpelling = true)]
        [DefaultDllImportSearchPaths(DllImportSearchPath.System32)]
        [return: MarshalAs(UnmanagedType.Bool)]
        internal static extern bool IsIconic(IntPtr window);

        [DllImport("user32.dll", ExactSpelling = true)]
        [DefaultDllImportSearchPaths(DllImportSearchPath.System32)]
        internal static extern IntPtr GetForegroundWindow();

        [DllImport("user32.dll", ExactSpelling = true)]
        [DefaultDllImportSearchPaths(DllImportSearchPath.System32)]
        internal static extern IntPtr GetShellWindow();

        [DllImport("user32.dll", ExactSpelling = true)]
        internal static extern IntPtr GetAncestor(IntPtr window, uint flags);

        [DllImport("user32.dll", CharSet = CharSet.Unicode, ExactSpelling = true)]
        internal static extern int GetClassNameW(IntPtr window, [Out] char[] className, int capacity);

        [DllImport("user32.dll", CharSet = CharSet.Unicode, ExactSpelling = true)]
        internal static extern IntPtr FindWindowExW(IntPtr parent, IntPtr after, string className, string windowName);

        [StructLayout(LayoutKind.Sequential)]
        internal struct LastInputInfo
        {
            public uint Size;
            public uint Tick;
        }

        [StructLayout(LayoutKind.Sequential)]
        internal struct GuiThreadInfo
        {
            public uint Size;
            public uint Flags;
            public IntPtr Active;
            public IntPtr Focus;
            public IntPtr Capture;
            public IntPtr MenuOwner;
            public IntPtr MoveSize;
            public IntPtr Caret;
            public Rect CaretRectangle;
        }

        [DllImport("user32.dll", ExactSpelling = true)]
        [DefaultDllImportSearchPaths(DllImportSearchPath.System32)]
        [return: MarshalAs(UnmanagedType.Bool)]
        internal static extern bool GetLastInputInfo(ref LastInputInfo info);

        [DllImport("user32.dll", ExactSpelling = true)]
        [DefaultDllImportSearchPaths(DllImportSearchPath.System32)]
        [return: MarshalAs(UnmanagedType.Bool)]
        internal static extern bool GetGUIThreadInfo(uint threadId, ref GuiThreadInfo info);

        [DllImport("user32.dll", ExactSpelling = true, SetLastError = true)]
        [DefaultDllImportSearchPaths(DllImportSearchPath.System32)]
        [return: MarshalAs(UnmanagedType.Bool)]
        internal static extern bool GetClientRect(IntPtr window, out Rect rectangle);

        [DllImport("user32.dll", ExactSpelling = true, SetLastError = true)]
        [DefaultDllImportSearchPaths(DllImportSearchPath.System32)]
        internal static extern IntPtr OpenInputDesktop(uint flags, [MarshalAs(UnmanagedType.Bool)] bool inherit, uint access);

        [DllImport("user32.dll", ExactSpelling = true, CharSet = CharSet.Unicode, SetLastError = true)]
        [DefaultDllImportSearchPaths(DllImportSearchPath.System32)]
        [return: MarshalAs(UnmanagedType.Bool)]
        internal static extern bool GetUserObjectInformationW(IntPtr handle, int index, [Out] char[] value, uint length, out uint needed);

        [DllImport("user32.dll", ExactSpelling = true)]
        [DefaultDllImportSearchPaths(DllImportSearchPath.System32)]
        [return: MarshalAs(UnmanagedType.Bool)]
        internal static extern bool CloseDesktop(IntPtr desktop);

        [DllImport("user32.dll", ExactSpelling = true, SetLastError = true)]
        [DefaultDllImportSearchPaths(DllImportSearchPath.System32)]
        [return: MarshalAs(UnmanagedType.Bool)]
        internal static extern bool PostMessageW(IntPtr window, uint message, IntPtr word, IntPtr data);

        [DllImport("wtsapi32.dll", ExactSpelling = true, SetLastError = true)]
        [DefaultDllImportSearchPaths(DllImportSearchPath.System32)]
        [return: MarshalAs(UnmanagedType.Bool)]
        internal static extern bool WTSQuerySessionInformationW(IntPtr server, int session, int information, out IntPtr buffer, out uint bytes);

        [DllImport("wtsapi32.dll", ExactSpelling = true)]
        [DefaultDllImportSearchPaths(DllImportSearchPath.System32)]
        internal static extern void WTSFreeMemory(IntPtr buffer);

        [DllImport("user32.dll", ExactSpelling = true, SetLastError = true)]
        [DefaultDllImportSearchPaths(DllImportSearchPath.System32)]
        internal static extern IntPtr SetThreadDpiAwarenessContext(IntPtr context);

        [DllImport("user32.dll", ExactSpelling = true)]
        [DefaultDllImportSearchPaths(DllImportSearchPath.System32)]
        [return: MarshalAs(UnmanagedType.Bool)]
        internal static extern bool SetForegroundWindow(IntPtr window);

        [DllImport("user32.dll", ExactSpelling = true)]
        [DefaultDllImportSearchPaths(DllImportSearchPath.System32)]
        [return: MarshalAs(UnmanagedType.Bool)]
        internal static extern bool ShowWindowAsync(IntPtr window, int command);

        [DllImport("user32.dll", ExactSpelling = true)]
        [DefaultDllImportSearchPaths(DllImportSearchPath.System32)]
        internal static extern IntPtr GetDCEx(IntPtr window, IntPtr clippingRegion, uint flags);

        [DllImport("user32.dll", ExactSpelling = true)]
        [DefaultDllImportSearchPaths(DllImportSearchPath.System32)]
        internal static extern int ReleaseDC(IntPtr window, IntPtr dc);

        [DllImport("gdi32.dll", ExactSpelling = true, SetLastError = true)]
        [DefaultDllImportSearchPaths(DllImportSearchPath.System32)]
        [return: MarshalAs(UnmanagedType.Bool)]
        internal static extern bool BitBlt(IntPtr target, int targetX, int targetY, int width, int height, IntPtr source, int sourceX, int sourceY, uint operation);
    }
}

namespace GsoLab.Interaction
{
    // Fixed visual profiles for the retained 1920x1200 fixture content only.
    public sealed class FrameObservation
    {
        public string BodySha256 { get; internal set; }
        public bool PanelMatches { get; internal set; }
        public bool SceneCandidate { get; internal set; }
    }

    public static class RulesFrameGate
    {
        public static FrameObservation Analyze(byte[] bytes, string language)
        {
            return AnalyzePanel(bytes, "rules", language);
        }

        public static FrameObservation AnalyzePanel(byte[] bytes, string panel, string language)
        {
            if (bytes == null || bytes.Length < 54 || bytes.Length > 16 * 1024 * 1024)
            { throw new ArgumentException("Bounded frame required.", "bytes"); }
            if (!string.Equals(language, "ru", StringComparison.Ordinal) && !string.Equals(language, "en", StringComparison.Ordinal))
            { throw new ArgumentException("Fixed language required.", "language"); }
            if (bytes[0] != 66 || bytes[1] != 77 || BitConverter.ToInt32(bytes, 18) != 1920 ||
                BitConverter.ToInt32(bytes, 22) != 1200 || BitConverter.ToInt16(bytes, 28) != 24 ||
                BitConverter.ToInt32(bytes, 30) != 0)
            { throw new InvalidOperationException("Expected uncompressed 1920x1200 24-bit BMP."); }
            using (var input = new MemoryStream(bytes, writable: false))
            using (var bitmap = new Bitmap(input))
            {
                var pixels = ReadPixels(bitmap);
                var body = new byte[1200 * 600 * 3];
                var background = 0;
                for (var y = 0; y < 600; y++)
                {
                    Buffer.BlockCopy(pixels, ((y + 290) * 1920 + 350) * 3, body, y * 1200 * 3, 1200 * 3);
                }
                for (var index = 0; index < body.Length; index += 3)
                {
                    if (body[index] == 43 && body[index + 1] == 33 && body[index + 2] == 24) { background++; }
                }
                string hash;
                using (var algorithm = SHA256.Create())
                { hash = ToHex(algorithm.ComputeHash(body)); }
                var buttonInk = 0;
                for (var y = 925; y < 947; y++)
                {
                    for (var x = 500; x < 531; x++)
                    {
                        var offset = (y * 1920 + x) * 3;
                        if (pixels[offset + 2] > 170 && pixels[offset + 1] > 100 && pixels[offset] < 90) { buttonInk++; }
                    }
                }
                var colors = new HashSet<int>();
                for (var y = 300; y < 880; y += 20)
                {
                    for (var x = 360; x < 1540; x += 20)
                    {
                        var offset = (y * 1920 + x) * 3;
                        colors.Add((pixels[offset] >> 4) | ((pixels[offset + 1] >> 4) << 4) | ((pixels[offset + 2] >> 4) << 8));
                    }
                }
                return new FrameObservation
                {
                    BodySha256 = hash,
                    PanelMatches = MatchesPanel(panel, language, hash, buttonInk),
                    // Absence and scene variation are prerequisites, not proof of control or acceptance.
                    SceneCandidate = background < 7200 && colors.Count > 32
                };
            }
        }

        internal static bool MatchesPanel(string panel, string language, string hash, int buttonInk)
        {
            var matches = string.Equals(panel, "rules", StringComparison.Ordinal)
                ? MatchesRules(language, hash)
                : string.Equals(hash, ExpectedBody(panel, language), StringComparison.Ordinal);
            return matches && buttonInk >= 20;
        }

        private static bool MatchesRules(string language, string hash)
        {
            // Reviewed OpenGL bodies in each language: legacy, round-win hint, combat only.
            switch (hash)
            {
                case "98ABF91AC6295CF2ECFAA9E4313D740D025C4F9B733732502E8476BDA431AC27":
                case "86BA70D3F8CD84758EDCE21ED29FB58BE4FC14F3DAF85937AE54A15F4D5B12AD":
                case "7D1C6CF7343467429FD77C0AB8D136F05AA51AABC32BEE21D5B78E8CCEC587B7":
                    return string.Equals(language, "en", StringComparison.Ordinal);
                case "7FBB711203E96B30136755219814B369E2BC7E521BCED8E67E8006F67DA5F505":
                case "0BD9BE80B3631F4AFD4C0D306E3802D2D2FE12FB7377380F3E237B4BFFB3F803":
                case "1D6CA1D4B456C0AD3951C42F7D1F7F7AC98B243E17617F001B33F025D1B727B3":
                    return string.Equals(language, "ru", StringComparison.Ordinal);
                default:
                    return false;
            }
        }

        private static string ExpectedBody(string panel, string language)
        {
            switch (panel)
            {
                case "ranks":
                    return string.Equals(language, "en", StringComparison.Ordinal) ?
                        "FD12421105BBE5FE38E4C5A3B1E218129FDE453DE5F037DAACEBF4A11C7D7DD0" :
                        "671EEE8068DB22686A7CB78219EC7ED62EA8C3BEF797BEF7948D636BB1DDAA98";
                case "profile":
                    return string.Equals(language, "en", StringComparison.Ordinal) ?
                        "A9B8D991F88C77EB280EC344153B026AD4C41E842B10BB7552D4C3B7A0C0ED47" :
                        "35818C10990551B35B5D06FEE3A576466B70A522358431BAC2BB311EA654B866";
                case "topall":
                    return string.Equals(language, "en", StringComparison.Ordinal) ?
                        "6095B3D59FB2C79C7F38A4D1BBC03FCCD57939E95852B3C0B03E9FFC2002E885" :
                        "C830ECFB036297BE9D5D4F9CFED6EF8F6DDB475C057C9D0B271247715E3BF5A1";
                default:
                    throw new ArgumentException("Fixed panel required.", "panel");
            }
        }

        internal static string ToHex(byte[] digest)
        {
            const string alphabet = "0123456789ABCDEF";
            var characters = new char[digest.Length * 2];
            for (var index = 0; index < digest.Length; index++)
            {
                characters[index * 2] = alphabet[digest[index] >> 4];
                characters[index * 2 + 1] = alphabet[digest[index] & 15];
            }
            return new string(characters);
        }

        internal static byte[] ReadPixels(Bitmap bitmap)
        {
            var data = bitmap.LockBits(new Rectangle(0, 0, 1920, 1200), ImageLockMode.ReadOnly, PixelFormat.Format24bppRgb);
            try
            {
                var pixels = new byte[1920 * 1200 * 3];
                for (var y = 0; y < 1200; y++)
                { Marshal.Copy(IntPtr.Add(data.Scan0, y * data.Stride), pixels, y * 1920 * 3, 1920 * 3); }
                return pixels;
            }
            finally { bitmap.UnlockBits(data); }
        }
    }

    public static class GunsFrameGate
    {
        // Fixed fixture backdrop only; these pixels are not a production-scene profile.
        public static FrameObservation Analyze(byte[] bytes, string expectedSha256)
        {
            if (bytes == null || bytes.Length < 54 || bytes.Length > 16 * 1024 * 1024 ||
                bytes[0] != 66 || bytes[1] != 77 || BitConverter.ToInt32(bytes, 18) != 1920 ||
                BitConverter.ToInt32(bytes, 22) != 1200 || BitConverter.ToInt16(bytes, 28) != 24 ||
                BitConverter.ToInt32(bytes, 30) != 0)
            { throw new ArgumentException("Expected bounded uncompressed 1920x1200 24-bit BMP.", "bytes"); }
            using (var input = new MemoryStream(bytes, writable: false))
            using (var bitmap = new Bitmap(input))
            {
                var pixels = RulesFrameGate.ReadPixels(bitmap);
                var body = new byte[800 * 400 * 3];
                var black = 0;
                for (var y = 0; y < 400; y++)
                {
                    Buffer.BlockCopy(pixels, (y + 350) * 1920 * 3, body, y * 800 * 3, 800 * 3);
                    // The buy-zone HUD occupies the left margin in the gap below menu items.
                    if (y >= 180 && y < 300) { Array.Clear(body, y * 800 * 3, 44 * 3); }
                }
                for (var offset = 0; offset < body.Length; offset += 3)
                { if (body[offset] == 0 && body[offset + 1] == 0 && body[offset + 2] == 0) { black++; } }
                string hash;
                using (var algorithm = SHA256.Create())
                { hash = RulesFrameGate.ToHex(algorithm.ComputeHash(body)); }
                return new FrameObservation
                {
                    BodySha256 = hash,
                    PanelMatches = black > 288000 && black < 319500 &&
                        string.Equals(hash, expectedSha256, StringComparison.Ordinal),
                    SceneCandidate = false
                };
            }
        }
    }

    internal interface IFocusPort
    {
        bool TryForeground(IntPtr window);
        bool FocusOwnedElement(IntPtr window);
    }

    internal static class OwnedFocus
    {
        internal static bool TryFocus(IFocusPort port, IntPtr window)
        {
            if (port == null) { throw new ArgumentNullException("port"); }
            if (window == IntPtr.Zero || window == new IntPtr(-1) || window == new IntPtr(0xffff))
            { throw new InvalidOperationException("A fixed owned HWND is required."); }
            if (port.TryForeground(window)) { return true; }
            // One scoped provider call, never an Alt key, desktop click, or global input.
            // The caller must independently recheck foreground, identity, desktop and dimensions.
            return port.FocusOwnedElement(window);
        }
    }

}

namespace GsoLab.Interaction
{
    public sealed class DesktopLaunchObservation
    {
        internal DesktopLaunchObservation(string code, string ownerCategory)
        {
            Code = code;
            OwnerCategory = ownerCategory;
        }

        public string Code { get; private set; }
        public string OwnerCategory { get; private set; }
    }

    public static class DesktopLaunchAdmission
    {
        private const uint RootAncestor = 2;
        private const uint RootOwnerAncestor = 3;
        private const uint MinimumTaskbarIdleMs = 30000;
        private const uint MinimumSteamWebIdleMs = 120000;
        private const string ExplorerTaskbar = "explorer_taskbar";
        private const string IdleTaskbar = "idle_taskbar";
        private const string WindowsTerminal = "windows_terminal";

        public static string Check(int sessionId, string steamExecutable)
        {
            return Observe(sessionId, steamExecutable).Code;
        }

        public static DesktopLaunchObservation Observe(int sessionId, string steamExecutable)
        {
            return Observe(sessionId, steamExecutable, IntPtr.Zero);
        }

        private static DesktopLaunchObservation Observe(int sessionId, string steamExecutable, IntPtr expectedForeground)
        {
            if (sessionId <= 0 || !NativeWindowPort.IsSessionActive(sessionId))
            { return new DesktopLaunchObservation("desktop_session_inactive", "not_observed"); }
            if (!NativeWindowPort.IsInputDesktopDefault())
            { return new DesktopLaunchObservation("desktop_unavailable", "not_observed"); }

            var window = NativeMethods.GetForegroundWindow();
            if (window == IntPtr.Zero || (expectedForeground != IntPtr.Zero && window != expectedForeground))
            { return new DesktopLaunchObservation("desktop_foreground_unverified", "unverified"); }
            var shellWindow = NativeMethods.GetShellWindow();
            if (window == shellWindow)
            {
                return ClassifyForeground(NativeMethods.GetForegroundWindow() == window, shellDesktop: true, executable: null, steamExecutable: steamExecutable);
            }

            uint processId;
            var threadId = NativeMethods.GetWindowThreadProcessId(window, out processId);
            if (threadId == 0 || processId == 0 || processId > int.MaxValue)
            { return new DesktopLaunchObservation("desktop_foreground_unverified", "unverified"); }

            using (var process = NativeMethods.OpenProcess(NativeMethods.ProcessQueryLimitedInformation, inherit: false, processId: (int)processId))
            {
                if (process.IsInvalid) { return new DesktopLaunchObservation("desktop_foreground_unverified", "unverified"); }
                var executable = NativeMethods.ReadExecutablePath(process);
                var explorerRole = HasExecutableName(executable, "explorer.exe")
                    ? ObserveExplorerRole(window, shellWindow, processId)
                    : null;
                var idleTaskbar = string.Equals(explorerRole, ExplorerTaskbar, StringComparison.Ordinal) &&
                    NativeMethods.GetAncestor(window, RootAncestor) == window &&
                    IsTaskbarIdle(window, threadId, sessionId);
                if (idleTaskbar && (!NativeWindowPort.IsSessionActive(sessionId) || !NativeWindowPort.IsInputDesktopDefault()))
                { return new DesktopLaunchObservation("desktop_unavailable", "not_observed"); }
                uint owner;
                var stable = NativeMethods.GetWindowThreadProcessId(window, out owner) == threadId && owner == processId &&
                    (!idleTaskbar || NativeMethods.GetShellWindow() == shellWindow) && NativeMethods.GetForegroundWindow() == window;
                return ClassifyForeground(stable, shellDesktop: false, executable: executable, steamExecutable: steamExecutable,
                    explorerRole: explorerRole, idleTaskbar: idleTaskbar);
            }
        }

        internal static DesktopLaunchObservation ClassifyForeground(bool stable, bool shellDesktop, string executable, string steamExecutable,
            string explorerRole = null, bool idleTaskbar = false)
        {
            if (!stable) { return new DesktopLaunchObservation("desktop_foreground_unverified", "unverified"); }
            if (shellDesktop) { return new DesktopLaunchObservation("ready", "shell_desktop"); }
            if (string.IsNullOrEmpty(executable))
            { return new DesktopLaunchObservation("desktop_foreground_unverified", "unverified"); }
            if (idleTaskbar && string.Equals(explorerRole, ExplorerTaskbar, StringComparison.Ordinal) && HasExecutableName(executable, "explorer.exe"))
            { return new DesktopLaunchObservation("ready", IdleTaskbar); }
            return string.Equals(executable, steamExecutable, StringComparison.OrdinalIgnoreCase)
                ? new DesktopLaunchObservation("ready", "configured_steam")
                : new DesktopLaunchObservation("desktop_busy", ClassifyBusyForeground(executable, steamExecutable, explorerRole));
        }

        public static long[] CaptureSteamWebForeground(int sessionId)
        {
            string reason;
            return CaptureIdleForeground(sessionId, rejectCaret: false, reason: out reason);
        }

        public static long[] CaptureIdleDesktopForeground(int sessionId)
        {
            string reason;
            return CaptureIdleForeground(sessionId, rejectCaret: true, reason: out reason);
        }

        public static string ReadIdleDesktopForegroundGate(int sessionId, out long[] snapshot)
        {
            string reason;
            snapshot = CaptureIdleForeground(sessionId, rejectCaret: true, reason: out reason);
            return reason;
        }

        public static long[] CaptureIdleMinimizedDesktopForeground(int sessionId)
        {
            string reason;
            return CaptureIdleForeground(sessionId, rejectCaret: true, reason: out reason, requireMinimized: true);
        }

        public static long[] CaptureIdleShellDesktopForeground(int sessionId)
        {
            string reason;
            return CaptureIdleForeground(sessionId, rejectCaret: true, reason: out reason, requireShellDesktop: true);
        }

        public static long[] CaptureIdleTaskbarForeground(int sessionId)
        {
            return CaptureIdleForegroundOfCategory(sessionId, IdleTaskbar);
        }

        public static long[] CaptureIdleTerminalForeground(int sessionId)
        {
            return CaptureIdleForegroundOfCategory(sessionId, WindowsTerminal);
        }

        private static long[] CaptureIdleForegroundOfCategory(int sessionId, string category)
        {
            var initial = CaptureIdleDesktopForeground(sessionId);
            if (initial.Length != 3 ||
                !string.Equals(Observe(sessionId, steamExecutable: null, expectedForeground: new IntPtr(initial[0])).OwnerCategory,
                    category, StringComparison.Ordinal))
            { return Array.Empty<long>(); }

            var observed = CaptureIdleDesktopForeground(sessionId);
            return observed.Length == 3 && observed[0] == initial[0] && observed[1] == initial[1] && observed[2] == initial[2]
                ? observed : Array.Empty<long>();
        }

        public static bool TryActivateSteamFromMinimizedForeground(int sessionId, long[] expected, long targetWindow,
            int processId, long startedUtcTicks, string expectedSid)
        {
            return string.Equals(RequestSteamFocus(sessionId, expected, targetWindow, processId, startedUtcTicks,
                expectedSid, CaptureIdleMinimizedDesktopForeground), "accepted", StringComparison.Ordinal);
        }

        public static string RequestSteamFocusFromShellDesktop(int sessionId, long[] expected, long targetWindow,
            int processId, long startedUtcTicks, string expectedSid)
        {
            return RequestSteamFocus(sessionId, expected, targetWindow, processId, startedUtcTicks, expectedSid,
                CaptureIdleShellDesktopForeground, allowRestore: true);
        }

        public static string RequestSteamFocusFromIdleTaskbar(int sessionId, long[] expected, long targetWindow,
            int processId, long startedUtcTicks, string expectedSid)
        {
            return RequestSteamFocus(sessionId, expected, targetWindow, processId, startedUtcTicks, expectedSid,
                CaptureIdleTaskbarForeground, allowRestore: true);
        }

        public static string RequestSteamFocusFromIdleTerminal(int sessionId, long[] expected, long targetWindow,
            int processId, long startedUtcTicks, string expectedSid)
        {
            return RequestSteamFocus(sessionId, expected, targetWindow, processId, startedUtcTicks, expectedSid,
                CaptureIdleTerminalForeground, allowRestore: true);
        }

        private static string RequestSteamFocus(int sessionId, long[] expected, long targetWindow,
            int processId, long startedUtcTicks, string expectedSid, Func<int, long[]> captureForeground, bool allowRestore = false)
        {
            if (expected == null || expected.Length != 3 || targetWindow == 0 || targetWindow == expected[0] || processId <= 0)
            { return "candidate_invalid"; }
            if (!string.Equals(ProcessTokenOwner.Check(processId, startedUtcTicks, expectedSid).Code, "verified", StringComparison.Ordinal))
            { return "target_owner_or_identity_changed"; }
            var window = new IntPtr(targetWindow);
            uint owner;
            if (NativeMethods.GetWindowThreadProcessId(window, out owner) == 0 || owner != (uint)processId)
            { return "target_window_process_changed"; }
            if (NativeMethods.GetAncestor(window, RootOwnerAncestor) != window)
            { return "target_is_not_root_owner"; }
            if (!NativeMethods.IsWindowVisible(window)) { return "target_hidden"; }
            var observed = captureForeground(sessionId);
            if (observed.Length != 3 || observed[0] != expected[0] || observed[1] != expected[1] ||
                observed[2] != expected[2]) { return "source_or_input_changed"; }
            if (NativeMethods.GetWindowThreadProcessId(window, out owner) == 0 || owner != (uint)processId)
            { return "target_window_process_changed"; }
            if (!NativeMethods.IsWindowVisible(window)) { return "target_hidden"; }
            if (NativeMethods.IsIconic(window))
            {
                if (!allowRestore) { return "target_minimized"; }
                const int restore = 9;
                return NativeMethods.ShowWindowAsync(window, restore) ? "restore_requested" : "windows_restore_denied";
            }
            return NativeMethods.SetForegroundWindow(window) ? "accepted" : "windows_foreground_denied";
        }

        public static bool MinimizeIdleDesktopForeground(int sessionId, long[] expected)
        {
            if (expected == null || expected.Length != 3) { return false; }
            var observed = CaptureIdleDesktopForeground(sessionId);
            if (observed.Length != 3 || observed[0] != expected[0] || observed[1] != expected[1] ||
                observed[2] != expected[2]) { return false; }
            const int minimize = 6;
            return NativeMethods.ShowWindowAsync(new IntPtr(observed[0]), minimize);
        }

        private static long[] CaptureIdleForeground(int sessionId, bool rejectCaret, out string reason,
            bool requireMinimized = false, bool requireShellDesktop = false)
        {
            reason = "session_inactive";
            using (var worker = Process.GetCurrentProcess())
            {
                if (worker.SessionId != sessionId || !NativeWindowPort.IsSessionActive(sessionId))
                { return Array.Empty<long>(); }
            }
            reason = "input_desktop_unavailable";
            if (!NativeWindowPort.IsInputDesktopDefault()) { return Array.Empty<long>(); }

            reason = "foreground_missing";
            var window = NativeMethods.GetForegroundWindow();
            if (window == IntPtr.Zero) { return Array.Empty<long>(); }
            reason = "shell_desktop_required";
            if (requireShellDesktop && window != NativeMethods.GetShellWindow()) { return Array.Empty<long>(); }
            uint owner;
            reason = "foreground_thread_unverified";
            var thread = NativeMethods.GetWindowThreadProcessId(window, out owner);
            if (thread == 0 || owner == 0 || owner > int.MaxValue) { return Array.Empty<long>(); }
            reason = "foreground_not_root_owner";
            if (NativeMethods.GetAncestor(window, RootOwnerAncestor) != window) { return Array.Empty<long>(); }
            reason = "foreground_not_visible";
            if (!NativeMethods.IsWindowVisible(window)) { return Array.Empty<long>(); }
            reason = requireMinimized ? "foreground_not_minimized" : "foreground_minimized";
            if (NativeMethods.IsIconic(window) != requireMinimized) { return Array.Empty<long>(); }

            reason = "gui_thread_unverified";
            var gui = new NativeMethods.GuiThreadInfo { Size = (uint)Marshal.SizeOf<NativeMethods.GuiThreadInfo>() };
            if (!NativeMethods.GetGUIThreadInfo(thread, ref gui)) { return Array.Empty<long>(); }
            reason = "foreground_not_gui_active";
            if (!requireShellDesktop && gui.Active != window) { return Array.Empty<long>(); }
            reason = "gui_caret_present";
            if (rejectCaret && gui.Caret != IntPtr.Zero) { return Array.Empty<long>(); }
            reason = "gui_capture_active";
            if (gui.Capture != IntPtr.Zero) { return Array.Empty<long>(); }
            reason = "gui_menu_active";
            if (gui.MenuOwner != IntPtr.Zero) { return Array.Empty<long>(); }
            reason = "gui_move_or_resize_active";
            if (gui.MoveSize != IntPtr.Zero) { return Array.Empty<long>(); }
            reason = "gui_state_flags_present";
            if (gui.Flags != 0) { return Array.Empty<long>(); }

            var input = new NativeMethods.LastInputInfo { Size = (uint)Marshal.SizeOf<NativeMethods.LastInputInfo>() };
            reason = "last_input_unverified";
            if (!NativeMethods.GetLastInputInfo(ref input)) { return Array.Empty<long>(); }
            reason = "input_idle_below_minimum";
            if (!HasInputIdle(input.Tick, input.Tick, unchecked((uint)Environment.TickCount), MinimumSteamWebIdleMs))
            { return Array.Empty<long>(); }
            uint currentOwner;
            reason = "foreground_changed_during_check";
            if (NativeMethods.GetForegroundWindow() != window || NativeMethods.GetWindowThreadProcessId(window, out currentOwner) != thread ||
                currentOwner != owner || (requireShellDesktop && window != NativeMethods.GetShellWindow())) { return Array.Empty<long>(); }

            reason = "native_gate_passed";
            return new[] { window.ToInt64(), owner, input.Tick };
        }

        private static bool IsTaskbarIdle(IntPtr taskbar, uint threadId, int sessionId)
        {
            using (var process = Process.GetCurrentProcess())
            {
                if (process.SessionId != sessionId) { return false; }
            }

            var input = new NativeMethods.LastInputInfo { Size = (uint)Marshal.SizeOf<NativeMethods.LastInputInfo>() };
            if (!NativeMethods.GetLastInputInfo(ref input)) { return false; }
            var firstInputTick = input.Tick;
            var gui = new NativeMethods.GuiThreadInfo { Size = (uint)Marshal.SizeOf<NativeMethods.GuiThreadInfo>() };
            if (!NativeMethods.GetGUIThreadInfo(threadId, ref gui) || !IsTaskbarThreadQuiet(taskbar, gui))
            { return false; }

            return HasNoVisibleTaskbarPopup(taskbar) &&
                NativeMethods.GetGUIThreadInfo(threadId, ref gui) && IsTaskbarThreadQuiet(taskbar, gui) &&
                NativeMethods.GetLastInputInfo(ref input) &&
                HasTaskbarInputIdle(firstInputTick, input.Tick, unchecked((uint)Environment.TickCount));
        }

        private static bool HasNoVisibleTaskbarPopup(IntPtr taskbar)
        {
            // Disallow an owned visible popup or an incomplete enumeration.
            NativeMethods.WindowCallback withoutPopup = (window, parameter) =>
            {
                if (window == taskbar || !NativeMethods.IsWindowVisible(window)) { return true; }
                var rootOwner = NativeMethods.GetAncestor(window, RootOwnerAncestor);
                return rootOwner != IntPtr.Zero && rootOwner != taskbar;
            };
            return NativeMethods.EnumWindows(withoutPopup, IntPtr.Zero);
        }

        internal static bool IsTaskbarThreadQuiet(IntPtr taskbar, NativeMethods.GuiThreadInfo gui)
        {
            return taskbar != IntPtr.Zero && gui.Active == taskbar && gui.Flags == 0 && gui.Capture == IntPtr.Zero &&
                gui.MenuOwner == IntPtr.Zero && gui.MoveSize == IntPtr.Zero && gui.Caret == IntPtr.Zero;
        }

        internal static bool HasTaskbarInputIdle(uint firstTick, uint lastTick, uint now)
        {
            return HasInputIdle(firstTick, lastTick, now, MinimumTaskbarIdleMs);
        }

        internal static bool HasInputIdle(uint firstTick, uint lastTick, uint now, uint minimumIdleMs)
        {
            // The 32-bit input timestamp can wrap. Reject a future timestamp or an ambiguous interval.
            var elapsed = unchecked(now - lastTick);
            return firstTick == lastTick && elapsed >= minimumIdleMs && elapsed <= int.MaxValue;
        }

        private static string ObserveExplorerRole(IntPtr window, IntPtr shellWindow, uint processId)
        {
            var root = NativeMethods.GetAncestor(window, RootAncestor);
            uint rootOwner;
            if (root == IntPtr.Zero || NativeMethods.GetWindowThreadProcessId(root, out rootOwner) == 0 || rootOwner != processId)
            { return "explorer_process"; }

            var className = new char[128];
            var count = NativeMethods.GetClassNameW(root, className, className.Length);
            if (count <= 0 || count >= className.Length - 1) { return "explorer_process"; }

            uint shellOwner;
            var shellOwned = shellWindow != IntPtr.Zero && NativeMethods.GetWindowThreadProcessId(shellWindow, out shellOwner) != 0 &&
                shellOwner == processId && NativeMethods.GetShellWindow() == shellWindow;
            var rootClass = new string(className, 0, count);
            var desktopView = shellOwned && IsDesktopHostClass(rootClass) &&
                NativeMethods.FindWindowExW(root, IntPtr.Zero, "SHELLDLL_DefView", windowName: null) != IntPtr.Zero;
            return ClassifyExplorerRole(rootClass, shellOwned, root == shellWindow, desktopView);
        }

        internal static string ClassifyExplorerRole(string rootClass, bool shellOwned, bool shellRoot, bool desktopView)
        {
            if (string.Equals(rootClass, "CabinetWClass", StringComparison.Ordinal) ||
                string.Equals(rootClass, "ExploreWClass", StringComparison.Ordinal))
            { return "explorer_folder"; }
            if (!shellOwned) { return "explorer_process"; }
            if (string.Equals(rootClass, "Shell_TrayWnd", StringComparison.Ordinal) ||
                string.Equals(rootClass, "Shell_SecondaryTrayWnd", StringComparison.Ordinal))
            { return ExplorerTaskbar; }
            if (shellRoot || (desktopView && IsDesktopHostClass(rootClass))) { return "explorer_desktop_surface"; }
            return IsDesktopHostClass(rootClass) ? "explorer_desktop_host" : "explorer_process";
        }

        private static bool IsDesktopHostClass(string rootClass)
        {
            return string.Equals(rootClass, "Progman", StringComparison.Ordinal) || string.Equals(rootClass, "WorkerW", StringComparison.Ordinal);
        }

        private static bool HasExecutableName(string executable, string expected)
        {
            return !string.IsNullOrEmpty(executable) &&
                string.Equals(executable.Substring(executable.LastIndexOf('\\') + 1), expected, StringComparison.OrdinalIgnoreCase);
        }

        private static string ClassifyBusyForeground(string executable, string steamExecutable, string explorerRole)
        {
            var name = executable.Substring(executable.LastIndexOf('\\') + 1);
            if (name.Equals("explorer.exe", StringComparison.OrdinalIgnoreCase)) { return explorerRole ?? "explorer_process"; }
            if (name.Equals("WindowsTerminal.exe", StringComparison.OrdinalIgnoreCase)) { return WindowsTerminal; }
            if (name.Equals("steam.exe", StringComparison.OrdinalIgnoreCase)) { return "other_steam"; }
            if (!name.Equals("steamwebhelper.exe", StringComparison.OrdinalIgnoreCase) || string.IsNullOrEmpty(steamExecutable))
            { return "other_application"; }

            var separator = steamExecutable.LastIndexOf('\\');
            return separator >= 0 && executable.StartsWith(steamExecutable.Substring(0, separator + 1), StringComparison.OrdinalIgnoreCase)
                ? "steam_web_helper"
                : "other_application";
        }
    }

    public sealed class ForegroundOwnerObservation
    {
        internal ForegroundOwnerObservation(int processId, string executablePath = null)
        {
            ProcessId = processId;
            if (string.IsNullOrEmpty(executablePath)) { return; }
            var name = executablePath.Substring(executablePath.LastIndexOf('\\') + 1);
            if (Regex.IsMatch(name, @"\A[A-Za-z0-9_. -]{1,96}\.[Ee][Xx][Ee]\z", RegexOptions.CultureInvariant, TimeSpan.FromMilliseconds(50)))
            {
                Executable = name;
            }
        }

        public int ProcessId { get; private set; }
        public string Executable { get; private set; }
    }

    public sealed class FocusObservation
    {
        public string Outcome { get; internal set; }
        public string Stage { get; internal set; }
        public bool ForegroundAttempted { get; internal set; }
        public bool? ForegroundAccepted { get; internal set; }
        public ForegroundOwnerObservation ForegroundBefore { get; internal set; }
        public ForegroundOwnerObservation ForegroundAfter { get; internal set; }
        public bool ProviderAttempted { get; internal set; }
        public string FailureCategory { get; internal set; }
        public int? FailureHResult { get; internal set; }
        public int? NativeFailureCode { get; internal set; }
        public int ElapsedMilliseconds { get; internal set; }
        public bool? Enabled { get; internal set; }
        public bool? KeyboardFocusable { get; internal set; }
        public bool? Offscreen { get; internal set; }
        public bool? WindowPatternAvailable { get; internal set; }
        public int? WindowVisualState { get; internal set; }
        public bool? WindowReady { get; internal set; }
        public string Method { get; internal set; }
    }

    internal interface IFocusDiagnosticsPort
    {
        FocusObservation ReadFocusObservation();
    }

    internal sealed class FocusRecorder
    {
        private readonly object _sync = new object();
        private readonly Stopwatch _clock = Stopwatch.StartNew();
        private string _outcome = "not_attempted";
        private string _stage = "none";
        private bool _foregroundAttempted;
        private bool? _foregroundAccepted;
        private ForegroundOwnerObservation _foregroundBefore;
        private ForegroundOwnerObservation _foregroundAfter;
        private bool _providerAttempted;
        private string _failureCategory = "none";
        private int? _hresult;
        private int? _nativeCode;
        private FocusObservation _sealed;
        private FocusCapabilities _capabilities;
        private string _method = "none";

        internal void ForegroundStarted(ForegroundOwnerObservation owner)
        { lock (_sync) { if (_sealed != null) { return; } _foregroundBefore = owner; _foregroundAttempted = true; _stage = "foreground"; } }
        internal void ForegroundReturned(bool accepted)
        { lock (_sync) { if (_sealed != null) { return; } _foregroundAccepted = accepted; _outcome = accepted ? "foreground_accepted" : "foreground_denied"; } }
        internal void ForegroundFinished(ForegroundOwnerObservation owner)
        { lock (_sync) { if (_sealed != null) { return; } _foregroundAfter = owner; } }
        internal void ProviderStarted()
        { lock (_sync) { if (_sealed != null) { return; } _providerAttempted = true; _stage = "provider_dispatch"; _outcome = "provider_running"; } }
        internal void Stage(string stage)
        { lock (_sync) { if (_sealed != null) { return; } _stage = stage; } }
        internal void IdentityMismatch()
        { lock (_sync) { if (_sealed != null) { return; } _outcome = "provider_identity_mismatch"; } }
        internal void ProviderReturned()
        { lock (_sync) { if (_sealed != null) { return; } _outcome = "provider_returned"; _stage = "provider_completed"; } }
        internal void TimedOut()
        { lock (_sync) { if (_sealed != null) { return; } _outcome = "provider_timeout"; Seal(); } }
        internal void Capabilities(FocusCapabilities capabilities)
        { lock (_sync) { if (_sealed != null) { return; } _capabilities = capabilities; } }
        internal bool TryStartSetFocus()
        {
            lock (_sync)
            {
                if (_sealed != null) { return false; }
                _method = "uia_set_focus";
                _stage = "set_focus";
                return true;
            }
        }
        internal void NotActivatable()
        { lock (_sync) { if (_sealed != null) { return; } _outcome = "provider_not_activatable"; } }

        internal void Failure(Exception error)
        {
            lock (_sync)
            {
                if (_sealed != null) { return; }
                if (!string.Equals(_outcome, "provider_identity_mismatch", StringComparison.Ordinal) &&
                    !string.Equals(_outcome, "provider_not_activatable", StringComparison.Ordinal))
                { _outcome = _providerAttempted ? "provider_exception" : "foreground_exception"; }
                _failureCategory = Classify(error);
                _hresult = error.HResult;
                var native = error as Win32Exception;
                _nativeCode = native == null ? (int?)null : native.NativeErrorCode;
            }
        }

        internal FocusObservation Seal()
        {
            lock (_sync)
            {
                if (_sealed != null) { return _sealed; }
                _clock.Stop();
                _sealed = new FocusObservation
                {
                    Outcome = _outcome,
                    Stage = _stage,
                    ForegroundAttempted = _foregroundAttempted,
                    ForegroundAccepted = _foregroundAccepted,
                    ForegroundBefore = _foregroundBefore,
                    ForegroundAfter = _foregroundAfter,
                    ProviderAttempted = _providerAttempted,
                    FailureCategory = _failureCategory,
                    FailureHResult = _hresult,
                    NativeFailureCode = _nativeCode,
                    ElapsedMilliseconds = (int)Math.Min(_clock.ElapsedMilliseconds, int.MaxValue),
                    Enabled = _capabilities == null ? (bool?)null : _capabilities.Enabled,
                    KeyboardFocusable = _capabilities == null ? (bool?)null : _capabilities.KeyboardFocusable,
                    Offscreen = _capabilities == null ? (bool?)null : _capabilities.Offscreen,
                    WindowPatternAvailable = _capabilities == null ? (bool?)null : _capabilities.WindowPattern,
                    WindowVisualState = _capabilities == null ? null : _capabilities.VisualState,
                    WindowReady = _capabilities == null ? (bool?)null : _capabilities.WindowReady,
                    Method = _method
                };
                return _sealed;
            }
        }

        private static string Classify(Exception error)
        {
            // Never retain or serialize the message, stack, source, exception data, or arbitrary type name.
            var name = error.GetType().FullName;
            if (string.Equals(name, "System.Windows.Automation.ElementNotAvailableException", StringComparison.Ordinal)) { return "element_unavailable"; }
            if (string.Equals(name, "System.Windows.Automation.ElementNotEnabledException", StringComparison.Ordinal)) { return "element_not_enabled"; }
            if (error is Win32Exception) { return "win32"; }
            if (error is UnauthorizedAccessException || error is System.Security.SecurityException) { return "access_denied"; }
            if (error is FileNotFoundException) { return "file_not_found"; }
            if (error is FileLoadException) { return "file_load"; }
            if (error is BadImageFormatException) { return "bad_image"; }
            if (error is TypeLoadException) { return "type_load"; }
            if (error is TypeInitializationException) { return "type_initialization"; }
            if (error is COMException) { return "com"; }
            if (error is InvalidOperationException) { return "invalid_operation"; }
            return error is ArgumentException ? "argument" : "unexpected";
        }
    }

    internal interface IFocusElement
    {
        int ProcessId { get; }
        IntPtr Window { get; }
        void SetFocus();
        FocusCapabilities Inspect();
    }

    internal sealed class FocusCapabilities
    {
        internal bool Enabled;
        internal bool KeyboardFocusable;
        internal bool Offscreen;
        internal bool WindowPattern;
        internal bool WindowReady;
        internal int? VisualState;
    }

    internal interface IFocusPlatform
    {
        bool TryForeground(IntPtr window);
        ForegroundOwnerObservation ReadForegroundOwner();
        IFocusElement Find(IntPtr window);
    }

    internal sealed class NativeFocusPort : IFocusPort, IFocusDiagnosticsPort
    {
        private readonly int _processId;
        private readonly IFocusPlatform _platform;
        private readonly int _waitMilliseconds;
        private readonly FocusRecorder _recorder = new FocusRecorder();

        internal NativeFocusPort(int processId) : this(processId, new NativeFocusPlatform(), 2000) { }
        internal NativeFocusPort(int processId, IFocusPlatform platform, int waitMilliseconds)
        {
            if (platform == null) { throw new ArgumentNullException("platform"); }
            if (waitMilliseconds < 1 || waitMilliseconds > 2000) { throw new ArgumentOutOfRangeException("waitMilliseconds"); }
            _processId = processId; _platform = platform; _waitMilliseconds = waitMilliseconds;
        }

        public bool TryForeground(IntPtr window)
        {
            _recorder.ForegroundStarted(ReadForegroundOwner());
            try
            {
                var accepted = _platform.TryForeground(window);
                _recorder.ForegroundReturned(accepted);
                return accepted;
            }
            catch (Exception error) { _recorder.Failure(error); throw; }
            finally { _recorder.ForegroundFinished(ReadForegroundOwner()); }
        }

        private ForegroundOwnerObservation ReadForegroundOwner()
        {
            try { return _platform.ReadForegroundOwner(); }
            catch (Exception) { return null; } // Optional diagnostics must not alter the activation or its error.
        }

        public bool FocusOwnedElement(IntPtr window)
        {
            _recorder.ProviderStarted();
            Exception error;
            bool completed;
            var focusRequested = false;
            try
            {
                completed = BoundedFocus.Observe(delegate
                {
                    _recorder.Stage("element_lookup");
                    var element = _platform.Find(window);
                    _recorder.Stage("identity_check");
                    if (element == null || element.ProcessId != _processId || element.Window != window)
                    {
                        _recorder.IdentityMismatch();
                        throw new InvalidOperationException("Focus provider identity differs.");
                    }
                    _recorder.Stage("capabilities");
                    var capabilities = element.Inspect();
                    if (capabilities == null) { throw new InvalidOperationException("Focus capabilities unavailable."); }
                    _recorder.Capabilities(capabilities);
                    if (element.ProcessId != _processId || element.Window != window)
                    {
                        _recorder.IdentityMismatch();
                        throw new InvalidOperationException("Focus provider identity changed during inspection.");
                    }
                    if (!capabilities.Enabled || capabilities.Offscreen)
                    {
                        _recorder.NotActivatable();
                        throw new InvalidOperationException("Owned UI element is disabled or offscreen.");
                    }
                    if (!capabilities.KeyboardFocusable)
                    {
                        _recorder.NotActivatable();
                        return;
                    }
                    if (!_recorder.TryStartSetFocus()) { return; }
                    element.SetFocus();
                    focusRequested = true;
                }, _waitMilliseconds, out error);
            }
            catch (Exception infrastructureError) { _recorder.Failure(infrastructureError); throw; }
            if (!completed)
            {
                _recorder.TimedOut();
                throw new InvalidOperationException("Focus provider timed out; do not retry. The owned game must be cleaned up.");
            }
            if (error != null)
            {
                _recorder.Failure(error);
                throw new InvalidOperationException("Owned focus provider failed.", error);
            }
            if (focusRequested) { _recorder.ProviderReturned(); }
            return focusRequested;
        }

        public FocusObservation ReadFocusObservation() { return _recorder.Seal(); }
    }

    internal sealed class NativeFocusPlatform : IFocusPlatform
    {
        public bool TryForeground(IntPtr window) { return NativeMethods.SetForegroundWindow(window); }

        public ForegroundOwnerObservation ReadForegroundOwner()
        {
            var window = NativeMethods.GetForegroundWindow();
            uint processId;
            if (window == IntPtr.Zero || NativeMethods.GetWindowThreadProcessId(window, out processId) == 0 ||
                processId == 0 || processId > int.MaxValue) { return null; }

            using (var process = NativeMethods.OpenProcess(NativeMethods.ProcessQueryLimitedInformation, inherit: false, processId: (int)processId))
            {
                if (process.IsInvalid) { return new ForegroundOwnerObservation((int)processId); }
                var path = NativeMethods.ReadExecutablePath(process);
                uint currentOwner;
                if (NativeMethods.GetWindowThreadProcessId(window, out currentOwner) == 0 || currentOwner != processId) { return null; }
                return new ForegroundOwnerObservation((int)processId, path);
            }
        }

        public IFocusElement Find(IntPtr window)
        {
            var element = System.Windows.Automation.AutomationElement.FromHandle(window);
            return element == null ? null : new NativeFocusElement(element);
        }
    }

    internal sealed class NativeFocusElement : IFocusElement
    {
        private readonly System.Windows.Automation.AutomationElement _element;
        internal NativeFocusElement(System.Windows.Automation.AutomationElement element) { _element = element; }
        public int ProcessId { get { return _element.Current.ProcessId; } }
        public IntPtr Window { get { return new IntPtr(_element.Current.NativeWindowHandle); } }
        public void SetFocus() { _element.SetFocus(); }
        public FocusCapabilities Inspect()
        {
            var current = _element.Current;
            object pattern;
            var available = _element.TryGetCurrentPattern(System.Windows.Automation.WindowPattern.Pattern, out pattern);
            var windowPattern = available ? pattern as System.Windows.Automation.WindowPattern : null;
            return new FocusCapabilities
            {
                Enabled = current.IsEnabled,
                KeyboardFocusable = current.IsKeyboardFocusable,
                Offscreen = current.IsOffscreen,
                WindowPattern = windowPattern != null,
                WindowReady = windowPattern != null && windowPattern.Current.WindowInteractionState == System.Windows.Automation.WindowInteractionState.ReadyForUserInteraction,
                VisualState = windowPattern == null ? (int?)null : (int)windowPattern.Current.WindowVisualState
            };
        }
    }

    internal static class BoundedFocus
    {
        internal static bool Invoke(Action action, int milliseconds)
        {
            Exception failure;
            var completed = Observe(action, milliseconds, out failure);
            if (failure != null) { throw new InvalidOperationException("Owned focus provider failed.", failure); }
            return completed;
        }

        internal static bool Observe(Action action, int milliseconds, out Exception failure)
        {
            if (action == null) { throw new ArgumentNullException("action"); }
            if (milliseconds < 1 || milliseconds > 2000) { throw new ArgumentOutOfRangeException("milliseconds"); }
            Exception captured = null;
            var thread = new Thread(delegate ()
            {
                try { action(); }
                catch (Exception error) { captured = error; } // Transfer failure; never let a provider crash the worker process.
            })
            { IsBackground = true };
            thread.SetApartmentState(ApartmentState.MTA);
            thread.Start();
            if (!thread.Join(milliseconds)) { failure = null; return false; }
            failure = captured; // Read only after Join; a timeout never reads a concurrently written exception.
            return true;
        }
    }

    public static class RussianWeaponMenuGate
    {
        private const int FrameWidth = 1920;
        private const int FrameHeight = 1200;
        private const int HeaderBytes = 54;

        private sealed class TextRegion
        {
            internal TextRegion(int x, int y, int width, int height, bool title, int pixels, string reference,
                byte minimumWhiteChannel = byte.MaxValue, string whiteEdges = null)
            {
                X = x;
                Y = y;
                Width = width;
                Height = height;
                Title = title;
                Pixels = pixels;
                Reference = Convert.FromBase64String(reference);
                MinimumWhiteChannel = minimumWhiteChannel;
                WhiteEdges = whiteEdges == null ? null : Convert.FromBase64String(whiteEdges);
            }

            internal readonly int X;
            internal readonly int Y;
            internal readonly int Width;
            internal readonly int Height;
            internal readonly bool Title;
            internal readonly int Pixels;
            internal readonly byte[] Reference;
            internal readonly byte MinimumWhiteChannel;
            internal readonly byte[] WhiteEdges;
        }

        // Two halves of the primary title, three weapon names, and the localized exit label.
        // The text mask excludes scenery, the selected-weapon suffix and the buy-zone HUD.
        private static readonly TextRegion[] Regions =
        {
            new TextRegion(x: 18, y: 371, width: 186, height: 36, title: true, pixels: 1324, reference: "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAADwAAAAAAAAAAAAAAAAAAAAAAAAAAAAAPAfAAAAAAAAAAAAAAAAAAAAAAAAAAAA4P8AAAAAAAAAAAAAAAAAAAAAAAAAAADAgwcAAAAAAAAAAAAAAAAAAAAAAAAAAAAPHvDw8OAH/+HhwQ/gAYAfPI8H7/BgDx7w8M/Dwz/8j4eHf+AfAP/wfzyez/M9eMDjPw+P//E8Hh7/w3sA/sf/8Xg+z/fgAY+HPDyfz/N4eD4fxwM8Pg+P4/C9x4MHPA/w/zw8z+H/eXgeD/DwPDzeg/ceDx7wPMD/8/D8h//n4fk/wMPz8HgP/D+8eMDxAP/Pw/M//p+H5/8AD8/Dwx/4//HDg8cDPDwPz+N5eB6eBwA8PA8Pf+C9xw8fHh7y8Hw+j+fh8Xw8COB4PB74wfM8H/g/+M/D4388nofH//A/gP/xf+ADz/N8wH/APw8P//A/Hh7+gf8A/MP/gA8ej/cAfAA8PDz4wX94eOAD+AHAB+8AHnw8/gEAAAAAAAAAAAAAAAAAAAAAPAB4AAAAAAAAAAAAAAAAAAAAAAAAAADwAPABAAAAAAAAAAAAAAAAAAAAAAAAAMADwAMAAAAAAAAAAAAAAAAAAAAAAAAAAA8ADwAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"),
            new TextRegion(x: 215, y: 371, width: 263, height: 36, title: true, pixels: 1848, reference: "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAACAAAAAgAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAADAAAAAYAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAADgAAgAEAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAABgAAYAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAB3gAMPw/8AB+8D/4APgH+IE/PA/4wePx+A988PA8PPwDA/4AGP4f/oF/+B/+AfwH/uE//g/+4fN8/Af/eHgeH/+BAXsADv+P/+E//I/3AJ6H//E//4f/8Xk+/sN7PDyPz/PAgXgAh4fH4fgQnsfxAM/D8wmex+fz8b0P7/F4Hp7n53ngQDyAw8Pz8DwAz/N4gOfw8ADPw/Pw8N6D93g8/8/78zxw4B/A4eF5eB6A5/k/wH94ePjh4Xl4+P/gefyf/+fteR448A/g8PA8PA/A8/wf4H88PPzx8Dw8/P/wPP7P//P3+A8cCABweHgengfweR4A8HgeHuB5eB4e3nt4Hg/g4fl5+AcODAIwPDyfz4d4PB4EeDyfb/A8Pp+P53kejw/y8Pw8/gMD/gEYHh7/w38/Hv8DPB7/83/+D//D87z/j/95eD4e74EB/wAMDw//wL8PD/8B/gf/+B//A//wePz/h/88PA/P9+AAHwCMhwc+gM+DB38A/wEe8If3AD98PP7/gz8enof3eTAAAAAEAAAAAAAAAAAAAAAAAMADAAAAAPDgAQAAAAAAABwAAAAGAAAAAAAAAAAAAAAAAOABAAAAAHjwAAAAAAAAAAYAAAAAAAAAAAAAAAAAAAAAAPAAAAAAADx4AAAAAAAAAAEAAAAAAAAAAAAAAAAAAAAAAHgAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA="),
            new TextRegion(x: 45, y: 431, width: 42, height: 27, title: false, pixels: 234, reference: "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAGDB8wD9gwPAP/4ABw3EcAA4Oh3MAODgczg/g4HA4/4DHw2EAAxsbxwEcTGT8A3Awm/EDwMFsxgEAB+MYBwAMjGMcADgwhHEAfuAQzgFgAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA=="),
            new TextRegion(x: 45, y: 463, width: 62, height: 24, title: false, pixels: 272, reference: "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAIMDBAADD/wAIcDgA4PAfAAccBgA4AAbAAccAAA/AAVDAGQDgAzAANnAHAOgADoAI3AAAO4ABMAZ/AEAOcACMwR98mAMMgGPwDB//AwPgPxwHwP9gAPgPhwEADhgAB8fBAIADB8CAcXAA4MAAMGAcGAA4OAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA", minimumWhiteChannel: 251),
            new TextRegion(x: 45, y: 492, width: 58, height: 26, title: false, pixels: 279, reference: "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAYMAADCAAGIABAziAAHAADg7gAAfwATg4wAMc4Afg4IAPUIAdgIMDOmADcAAeH+yACMABbGyQA2MAB7CxYQ6MARzAbMb/EAZwALMZ/+M/wAGMY4CD/wAHMI4BDgcHHOAQDjgMGHCAQzjgMODAAQAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"),
            new TextRegion(x: 46, y: 666, width: 84, height: 28, title: false, pixels: 562, reference: "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAMA/AAAAAAAAAAAA/A8AAAAAAAAAAMD/AAAAAAAAAAAAPB4AAAAAAAAAAMDj8ACexwMG8B8APA4P4Hk8/AP/AcB/8AAe7+F/8B8A/AcP4OEODgfvAcD/8Q8efOBwcB4APBz/58EHDw/nAcDD83AefPDweB4APDwP78EHDofjAcDD8fAe7uBwOB4A/B8P5/Ee/uf/A8D/8D+ex8E//j8A/AP/4Hk8YOD/AwAAAAAAAAAAHjwAAAAAAAAAAODBAwAAAAAAAAAAHjwAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA",
                // Extra white pixels bordering the exit text in the two reviewed Nuke masks.
                whiteEdges: "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAABAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAQAAAAAAAAAAAAEAAAAAAAAAAAAAAQBAAIQZAAAAABAAAAAAAAAAAACAAAAAAAAAAAAAAAgAABARkQgAAAAAADAAghCAiAAAACIAAAAAAIAIAAAAAIgAAAAAAAAAAAAAACAIAQgEAAAgAgAAERGJBAAAACCACAAAAAAAAAAAAUAAKAIAAAAAAAQAAwRAmAEAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA")
        };

        public static bool Matches(byte[] bytes)
        {
            if (bytes == null || bytes.Length != HeaderBytes + FrameWidth * FrameHeight * 3 || bytes[0] != 66 || bytes[1] != 77 ||
                BitConverter.ToInt32(bytes, 2) != bytes.Length || BitConverter.ToInt32(bytes, 10) != HeaderBytes ||
                BitConverter.ToInt32(bytes, 14) != 40 || BitConverter.ToInt32(bytes, 18) != FrameWidth ||
                BitConverter.ToInt32(bytes, 22) != FrameHeight || BitConverter.ToUInt16(bytes, 26) != 1 ||
                BitConverter.ToUInt16(bytes, 28) != 24 || BitConverter.ToInt32(bytes, 30) != 0)
            { return false; }

            foreach (var region in Regions)
            {
                if (!MatchesRegion(bytes, region, occludedColumns: null) &&
                    (!region.Title || !MatchesTitleWithGlare(bytes, region)))
                { return false; }
            }
            return true;
        }

        private static bool MatchesTitleWithGlare(byte[] bytes, TextRegion region)
        {
            const int marginRows = 8;
            const int minimumBrightRows = 3;
            var occludedColumns = new bool[region.Width];
            var occludedWidth = 0;
            for (var x = 0; x < region.Width; x++)
            {
                // Bright background must be visible both above and below the title strokes.
                if (CountBrightMargin(bytes, region, x, fromRow: 0, toRow: marginRows) < minimumBrightRows ||
                    CountBrightMargin(bytes, region, x, fromRow: region.Height - marginRows, toRow: region.Height) < minimumBrightRows)
                { continue; }
                occludedColumns[x] = true;
                occludedWidth++;
            }
            return occludedWidth > 0 && occludedWidth * 10 <= region.Width &&
                MatchesRegion(bytes, region, occludedColumns);
        }

        private static int CountBrightMargin(byte[] bytes, TextRegion region, int x, int fromRow, int toRow)
        {
            var brightRows = 0;
            for (var y = fromRow; y < toRow; y++)
            {
                var offset = PixelOffset(region.X + x, region.Y + y);
                if (!MaskContains(region.Reference, y * region.Width + x) &&
                    bytes[offset + 2] >= 225 && bytes[offset + 1] >= 215 && bytes[offset] >= 180)
                {
                    brightRows++;
                }
            }
            return brightRows;
        }

        private static bool MatchesRegion(byte[] bytes, TextRegion region, bool[] occludedColumns)
        {
            var expected = region.Pixels;
            var hits = 0;
            var extra = 0;
            var reviewedEdgesOnly = region.WhiteEdges != null;
            var maskIndex = 0;
            for (var y = 0; y < region.Height; y++)
            {
                var offset = PixelOffset(region.X, region.Y + y);
                for (var x = 0; x < region.Width; x++, offset += 3, maskIndex++)
                {
                    var reference = MaskContains(region.Reference, maskIndex);
                    if (occludedColumns != null && occludedColumns[x])
                    {
                        if (reference) { expected--; }
                        continue;
                    }

                    // The AK-47 label can blend slightly with the background. Other labels require exact white.
                    var matchesColor = region.Title
                        ? bytes[offset + 2] >= 248 && bytes[offset + 1] >= 192 && bytes[offset] < 240
                        : bytes[offset + 2] >= region.MinimumWhiteChannel && bytes[offset + 1] >= region.MinimumWhiteChannel &&
                          bytes[offset] >= region.MinimumWhiteChannel;
                    if (!matchesColor) { continue; }
                    if (reference) { hits++; }
                    else
                    {
                        extra++;
                        if (reviewedEdgesOnly && !MaskContains(region.WhiteEdges, maskIndex)) { reviewedEdgesOnly = false; }
                    }
                }
            }

            var fullLabelWithEdges = reviewedEdgesOnly && hits == region.Pixels;
            return expected * 10 >= region.Pixels * 9 && hits * 10 >= expected * 9 &&
                   (extra * 10 <= expected || fullLabelWithEdges);
        }

        private static int PixelOffset(int x, int y)
        {
            return HeaderBytes + ((FrameHeight - 1 - y) * FrameWidth + x) * 3;
        }

        private static bool MaskContains(byte[] mask, int index)
        {
            return (mask[index >> 3] & (1 << (index & 7))) != 0;
        }
    }
}
