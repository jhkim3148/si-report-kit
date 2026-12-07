import sys, os, win32com.client as w
src, out = [os.path.abspath(a) for a in sys.argv[1:3]]
app = w.Dispatch("PowerPoint.Application")
p = app.Presentations.Open(src, True, False, False)
p.SaveAs(out, 32)
p.Close()
print('pdf ok')
