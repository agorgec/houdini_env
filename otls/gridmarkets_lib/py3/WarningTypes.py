import hou, constants
from abc import ABC
from utility.objects import WarningType
from dataclasses import dataclass

@dataclass
class WarningTypes(ABC):
    pass

# --------- Definitions for SOPs level warnings --------------

@dataclass
class SOPNodeWarningTypes(WarningTypes):
    timeshift:WarningType = WarningType("timeshift", 
                                        constants.NODETYPES.sop_nodes["timeshift"], 
                                        conditions={
                                            constants.NODETYPES.sop_nodes["timeshift"].parmTemplateGroup().find("frame") : {hou.Parm.isTimeDependent:True,},
                                            "flag:SOPNode:SOPNode:and": {"ancestors.allImport": True}
                                        },
                                        message = "Ensure all frames for %s are included in your submission.",
                                        message_subs = ("source", "path"))
    filecache:WarningType = WarningType("filecache",
                                        constants.NODETYPES.sop_nodes["filecache::2.0"],
                                        conditions={
                                            constants.NODETYPES.sop_nodes['filecache::2.0'].parmTemplateGroup().find("loadfromdisk") : {hou.Parm.eval:True}
                                        },
                                        message = "Load From Disk turned off on %s.  It is advisable to turn this on to prevent overcharges for resimulation on render machines.",
                                        message_subs = ("source", "path"))
    
@dataclass
class SOPJobWarningTypes(WarningTypes):
    pass

# --------- Definitions for LOPs level warnings --------------

@dataclass
class LOPNodeWarningTypes(WarningTypes):
    sopimport : WarningType
    sopimport = WarningType("sopimport",
                            constants.NODETYPES.lop_nodes['sopimport'],
                            conditions={
                                constants.NODETYPES.lop_nodes['sopimport'].parmTemplateGroup().find("savepath") : {hou.Parm.isDisabled: True, hou.Parm.evalAsString: "",},
                                "flag::gm_object:and": {"_renderhusk": True}
                            },
                            message = "Save Path on %s is disabled or not set.  Turning this option on and setting an export path is the recommended way to render with Husk while importing SOP networks.",
                            message_subs = ("source", "path"))
    
class LOPJobWarningTypes(WarningTypes):
    pass

# --------- Definitions for TOPs level warnings --------------
@dataclass
class TOPNodeWarningTypes(WarningTypes):
    pass

@dataclass
class TOPJobWarningTypes(WarningTypes):
    pass