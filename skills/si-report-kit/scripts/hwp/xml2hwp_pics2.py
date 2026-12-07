import sys, os, win32com.client as win32
from PIL import Image
src, hwp_out, pdf_out = [os.path.abspath(a) for a in sys.argv[1:4]]
pairs = [a.split('=', 1) for a in sys.argv[4:]]
hwp = win32.dynamic.Dispatch("HWPFrame.HwpObject")
hwp.RegisterModule("FilePathCheckDLL", "FilePathCheckerModule")
print("open", hwp.Open(src, "HWPML2X", "forceopen:true"))
act = hwp.HAction; ps = hwp.HParameterSet
W = 121.0
for tag, pic in pairs:
    W = 121.0
    if '@' in pic: pic, W = pic.split('@'); W = float(W)
    pic = os.path.abspath(pic)
    hwp.MovePos(2, 0, 0)
    act.GetDefault("RepeatFind", ps.HFindReplace.HSet)
    ps.HFindReplace.FindString = f"[[{tag}]]"
    ps.HFindReplace.IgnoreMessage = 1
    ps.HFindReplace.Direction = hwp.FindDir("AllDoc")
    ok = act.Execute("RepeatFind", ps.HFindReplace.HSet)
    im = Image.open(pic); h = W * im.height / im.width
    if ok:
        act.Run("Delete")
        c = hwp.InsertPicture(pic, True, 1, False, False, 0, int(round(W)), int(round(h)))
    print(tag, ok, round(h, 1))
print("pages", hwp.PageCount)
hwp.SaveAs(hwp_out, "HWP", ""); hwp.Clear(1)
hwp.Open(hwp_out, "HWP", "forceopen:true")
print("pages2", hwp.PageCount)
hwp.SaveAs(pdf_out, "PDF", ""); hwp.Clear(1); hwp.Quit()
