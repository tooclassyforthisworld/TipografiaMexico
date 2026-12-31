#!/usr/bin/env python3
"""Write sources/Mexico.designspace and harmonise UFO font info (names, classes, vertical metrics).

wdth values are the mean advance width of A-Z a-z 0-9 relative to each group's middle master, averaged over
the Bold and Regular groups (measured; see README): Serie1/4PA 109.1 ... Serie3/4PE 90.8. Serie1 is the WIDEST.
Usage: make_designspace.py SOURCES_DIR
"""
import sys, os
import ufoLib2
from fontTools.designspaceLib import (DesignSpaceDocument, AxisDescriptor, SourceDescriptor,
                                      InstanceDescriptor, AxisLabelDescriptor)

WDTH = {"Serie1": 109.1, "Serie1.5": 104.6, "Serie2": 100.0, "Serie2.5": 95.4, "Serie3": 90.8}
PAIR = {"Serie1": "Serie4PA", "Serie1.5": "Serie4PB", "Serie2": "Serie4PC", "Serie2.5": "Serie4PD", "Serie3": "Serie4PE"}
WIDTH_CLASS = {109.1: 6, 104.6: 6, 100.0: 5, 95.4: 4, 90.8: 4}
SKIP = ["arrowD2", "arrowD3", "arrowD4", "arrowD5", "estimate", "uni0472", "uni0473"]
VERT = dict(ascender=718, descender=-282, capHeight=718, xHeight=524,
            openTypeHheaAscender=718, openTypeHheaDescender=-282, openTypeHheaLineGap=0,
            openTypeOS2TypoAscender=718, openTypeOS2TypoDescender=-282, openTypeOS2TypoLineGap=0,
            openTypeOS2WinAscent=1210, openTypeOS2WinDescent=500)   # clip box for stacked-mark capitals and dot-below descenders (see build_latin_coverage.py)

def main(src):
    doc = DesignSpaceDocument()
    w = AxisDescriptor(); w.tag, w.name, w.minimum, w.default, w.maximum = "wght", "Weight", 400, 400, 700
    w.axisLabels = [AxisLabelDescriptor(name="Regular", userValue=400, elidable=True),
                    AxisLabelDescriptor(name="Bold", userValue=700)]
    d = AxisDescriptor(); d.tag, d.name, d.minimum, d.default, d.maximum = "wdth", "Width", 90.8, 100, 109.1
    d.axisLabels = [AxisLabelDescriptor(name="Condensed", userValue=90.8),
                    AxisLabelDescriptor(name="Normal", userValue=100, elidable=True),
                    AxisLabelDescriptor(name="Extended", userValue=109.1)]
    doc.addAxis(w); doc.addAxis(d)
    for bold, reg in PAIR.items():
        for serie, wt, sty in ((bold, 700, "Bold"), (reg, 400, "Regular")):
            s = SourceDescriptor(); s.filename = f"Mexico-{serie}.ufo"; s.name = f"Mexico {serie}"
            s.familyName = "Mexico"; s.styleName = f"{sty} {serie}"
            s.location = {"Weight": wt, "Width": WDTH[bold]}
            doc.addSource(s)
            f = ufoLib2.Font.open(os.path.join(src, s.filename)); i = f.info
            i.familyName = "Mexico"; i.styleName = s.styleName
            i.styleMapFamilyName = f"Mexico {serie}"; i.styleMapStyleName = "bold" if wt == 700 else "regular"
            i.postscriptFontName = f"Mexico-{serie.replace('.', '_')}-{sty}"
            i.openTypeOS2WeightClass = wt; i.openTypeOS2WidthClass = WIDTH_CLASS[WDTH[bold]]
            i.versionMajor, i.versionMinor = 3, 0
            for k, v in VERT.items(): setattr(i, k, v)
            # drop the name records inherited from the static OTFs; fontmake rebuilds them from the fields above
            i.openTypeNameRecords = []
            for k in ("openTypeNamePreferredFamilyName", "openTypeNamePreferredSubfamilyName", "openTypeNameVersion",
                      "openTypeNameUniqueID", "openTypeNameDescription", "openTypeNameCompatibleFullName", "openTypeNameWWSFamilyName"):
                setattr(i, k, None)
            i.openTypeNameLicense = "This font is in the public domain."
            i.openTypeNameDesigner = "Sergio Nunez Guzman"
            i.openTypeNameLicenseURL = None
            i.trademark = "MEXICO is a trademark of uevo."
            i.openTypeOS2Selection = [7]            # USE_TYPO_METRICS
            i.openTypeOS2Type = [0]                  # installable embedding (OFL)
            i.copyright = "Tipografia Mexico (public domain). Designer: Sergio Nunez Guzman (uevo), for SICT/SEDATU."
            if serie == "Serie4PC":     # default master = the family's plain Regular (drives the variable font's names)
                i.styleName = "Regular"; i.styleMapFamilyName = "Mexico"; i.postscriptFontName = "Mexico-Regular"
                s.styleName = "Regular"
            f.save(os.path.join(src, s.filename), overwrite=True)
    for (name, wt, wd) in (("Condensed", 400, 90.8), ("Regular", 400, 100), ("Extended", 400, 109.1),
                           ("Condensed Bold", 700, 90.8), ("Bold", 700, 100), ("Extended Bold", 700, 109.1)):
        inst = InstanceDescriptor(); inst.familyName = "Mexico"; inst.styleName = name
        inst.name = f"Mexico {name}"; inst.filename = f"instances/Mexico-{name.replace(' ', '')}.ufo"; inst.postScriptFontName = f"Mexico-{name.replace(' ', '')}"; 
        width_name = name.replace(" Bold", "").replace("Bold", "").strip()
        width_name = "" if width_name in ("", "Regular") else width_name
        inst.styleMapFamilyName = ("Mexico " + width_name).strip()          # RIBBI linking: width goes in the family name
        inst.styleMapStyleName = "bold" if wt == 700 else "regular"; inst.location = {"Weight": wt, "Width": wd}
        doc.addInstance(inst)
    doc.lib["public.skipExportGlyphs"] = SKIP
    doc.write(os.path.join(src, "Mexico.designspace"))
    print("designspace written;", len(doc.sources), "sources,", len(doc.instances), "instances")

if __name__ == "__main__":
    main(sys.argv[1])
