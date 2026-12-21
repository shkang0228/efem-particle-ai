import sys, json
from OCP.STEPCAFControl import STEPCAFControl_Reader
from OCP.TDocStd import TDocStd_Document
from OCP.TCollection import TCollection_ExtendedString
from OCP.XCAFDoc import XCAFDoc_DocumentTool
from OCP.TDF import TDF_LabelSequence
from OCP.TDataStd import TDataStd_Name
from OCP.Bnd import Bnd_Box
from OCP.BRepBndLib import BRepBndLib
from OCP.GProp import GProp_GProps
from OCP.BRepGProp import BRepGProp
from OCP.TopLoc import TopLoc_Location

doc = TDocStd_Document(TCollection_ExtendedString("doc"))
r = STEPCAFControl_Reader(); r.SetNameMode(True)
assert r.ReadFile(sys.argv[1]) == 1
r.Transfer(doc)
st = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())

def name(l):
    a = TDataStd_Name()
    return a.Get().ToExtString() if l.FindAttribute(TDataStd_Name.GetID_s(), a) else "?"

out = []
def walk(lab, loc):
    if st.IsReference_s(lab):
        ref = st.GetReferredShape_s(lab) if False else None
        from OCP.TDF import TDF_Label
        ref = TDF_Label(); st.GetReferredShape_s(lab, ref)
        walk2(ref, loc.Multiplied(st.GetLocation_s(lab)), name(lab))
    else:
        walk2(lab, loc, name(lab))
def walk2(lab, loc, nm):
    if st.IsAssembly_s(lab):
        seq = TDF_LabelSequence(); st.GetComponents_s(lab, seq)
        for i in range(1, seq.Length()+1): walk(seq.Value(i), loc)
    else:
        s = st.GetShape_s(lab).Moved(loc)
        b = Bnd_Box(); BRepBndLib.Add_s(s, b, True)
        if b.IsVoid():                                  # 형상 없는 부품(빈 파트·스케치)은 건너뜀
            return
        x0,y0,z0,x1,y1,z1 = b.Get()
        g = GProp_GProps(); BRepGProp.VolumeProperties_s(s, g)
        out.append(dict(n=name(lab) if name(lab)!="?" else nm, size=[round(x1-x0,1),round(y1-y0,1),round(z1-z0,1)],
                        mn=[round(x0),round(y0),round(z0)], vol_cm3=round(g.Mass()/1000,2)))
roots = TDF_LabelSequence(); st.GetFreeShapes(roots)
for i in range(1, roots.Length()+1): walk(roots.Value(i), TopLoc_Location())
json.dump(out, open(sys.argv[2], "w", encoding="utf-8"), ensure_ascii=False, indent=0)
print(len(out))
