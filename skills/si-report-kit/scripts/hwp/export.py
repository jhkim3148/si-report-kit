import sys, os, win32com.client as win32
src, dst, fmt = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]), sys.argv[3]
hwp = win32.dynamic.Dispatch("HWPFrame.HwpObject"); hwp.RegisterModule("FilePathCheckDLL", "FilePathCheckerModule")
hwp.Open(src, "HWP", "forceopen:true")
print("pages", hwp.PageCount)
if fmt == "PDF":
    tmp = dst + ".tmp.hwp"; hwp.SaveAs(tmp, "HWP", ""); hwp.Clear(1); hwp.Open(tmp, "HWP", "forceopen:true")
print("saved", hwp.SaveAs(dst, fmt, "")); hwp.Clear(1); hwp.Quit()
