#!/usr/bin/env python3
"""Replace the fvar named instances (gftools-fix-font regenerates wght-only ones) with the six styles of the
designspace: Condensed / Regular / Extended x Regular / Bold.
Usage: postprocess_vf.py VARIABLE_TTF"""
import sys
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._f_v_a_r import NamedInstance
from fontTools.designspaceLib import DesignSpaceDocument

def main(path, designspace):
    f = TTFont(path); doc = DesignSpaceDocument.fromfile(designspace)
    fvar = f["fvar"]; name = f["name"]
    fvar.instances = []
    for inst in doc.instances:
        ni = NamedInstance(); ni.subfamilyNameID = name.addName(inst.styleName)
        ni.coordinates = {"wght": inst.location["Weight"], "wdth": inst.location["Width"]}
        fvar.instances.append(ni)
    f.save(path); print("fvar instances:", [i.styleName for i in doc.instances])

if __name__ == "__main__":
    main(*sys.argv[1:3])
