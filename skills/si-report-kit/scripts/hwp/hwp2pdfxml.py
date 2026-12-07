import sys, os, win32com.client as win32
src, pdf, xml = [os.path.abspath(a) for a in sys.argv[1:4]]
hwp = win32.dynamic.Dispatch("HWPFrame.HwpObject")
hwp.RegisterModule("FilePathCheckDLL", "FilePathCheckerModule")
print("open", hwp.Open(src, "HWP", "forceopen:true;readonly:true"))
print("pages", hwp.PageCount)
print("pdf", hwp.SaveAs(pdf, "PDF", ""))
hwp.Clear(1)
hwp.Open(src, "HWP", "forceopen:true;readonly:true")
print("xml", hwp.SaveAs(xml, "HWPML2X", ""))
hwp.Clear(1); hwp.Quit()
