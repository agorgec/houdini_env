import hou, pathlib, re # type: ignore
from typing import Literal
from dataclasses import dataclass

def findNodesBySubstring(substring: str):
    return set(hou.nodeTypeCategories()[c].nodeTypes()[n] for c in hou.nodeTypeCategories() for n in hou.nodeTypeCategories()[c].nodeTypes() if substring in n.lower())

def findNodesBySubstringContext(context):
    def contextNodes_closure(substring)->set:
        return set(hou.nodeTypeCategories()[context].nodeTypes()[n] for n in hou.nodeTypeCategories()[context].nodeTypes() if substring in n.lower())
    
    return contextNodes_closure
    
class NODETYPES:
    # ------------------- LOPS ---------------------------------------
    lop_nodes           = hou.nodeTypeCategories()['Lop'].nodeTypes()
    lop_closure         = findNodesBySubstringContext("Lop")
    karma_lop           = lop_closure('karmarender')
    redshift_lops       = lop_closure("redshift")
    vray_lops           = lop_closure("vray")
    arnold_lops         = lop_closure("arnold")
    rendersettings_lop  = lop_closure('rendersettings')
    import_lops         = lop_closure("import")
    sop_create          = lop_closure("sopcreate")

    # ------------------- ROPS ---------------------------------------
    rop_nodes           = hou.nodeTypeCategories()['Driver'].nodeTypes()
    rop_closure         = findNodesBySubstringContext("Driver")
    mantra_rop          = rop_closure('ifd')
    karma_rop           = rop_closure('karma')
    redfshift_rop       = rop_closure('redshift')
    arnold_rop          = rop_closure('arnold')
    vray_rop            = rop_closure('vray')
    arnold_rop          = rop_closure('arnold')

    # ------------------- TOPS ---------------------------------------
    top_nodes           = hou.nodeTypeCategories()['Top'].nodeTypes()
    top_closure         = findNodesBySubstringContext("Top")
    rop_fetch_top       = top_closure("ropfetch")
    karma_top           = top_closure("karma")
    mantra_top          = top_closure("mantra")
    image_output_top    = top_closure("ropimage")
    opengl_top          = top_closure("ropopengl")
    geometry_rop_top    = top_closure("ropgeometry")

    # ------------------- SOPS ---------------------
    sop_nodes               = hou.nodeTypeCategories()['Sop'].nodeTypes()
    sop_closure             = findNodesBySubstringContext("Sop")
    filecache_nodes         = sop_closure("filecache")
    other_import_nodes       = sop_closure("file").difference(filecache_nodes.union(sop_closure("pro")))
    # other_import_nodes  = [node for name,node in sop_nodes.items() if "file" in name and "cache" not in name and "pro" not in name]
    object_merge_nodes      = sop_closure("object_merge")

    # ------------------- GridMarkets Nodes --------------------------
    gridmarkets_nodes   = findNodesBySubstring("gridmarkets")

    # ------------------- 3rd Party Nodes ----------------------------
    axiom_nodes         = findNodesBySubstring("axiom")
    mops_nodes          = findNodesBySubstring("mops")

    # ------------------- GridMarkets Mapping (Do not touch) ---------
    product_mapping = {
        "arnold"    : "htoa",
        "redshift"  : "hou_redshift",
        "renderman" : "prman",
        "vray"      : "hou_vray",
        "mops"      : "hou_mops",
        "axiom"     : "hou_axiom",
        "pdg"       : "hou_pdg"
    }

    def general_type(node: hou.Node):
        type_dict = {
            "mantra"            :[*NODETYPES.mantra_rop, *NODETYPES.mantra_top],
            "karma"             :[*NODETYPES.karma_lop, *NODETYPES.karma_top, *NODETYPES.karma_rop],
            "redshift"          :[*NODETYPES.redshift_lops, *NODETYPES.redfshift_rop],
            "arnold"            :[*NODETYPES.arnold_lops, *NODETYPES.arnold_rop],
            "vray"              :[*NODETYPES.vray_lops, *NODETYPES.vray_rop],
            "rendersettings"    :[*NODETYPES.rendersettings_lop],
            "opengl"            :[*NODETYPES.opengl_top],
            }
        try:
            return next((i for i in type_dict if node.type() in type_dict[i]))
        except KeyError:
            return None
        except StopIteration:
            return node.name()
        
    def output_parm(node: hou.Node):
        parm_dict = {
            "picture"                   :[*NODETYPES.karma_lop],
            "vm_picture"                :[*NODETYPES.mantra_rop],
            "productName"               :[*NODETYPES.arnold_lops],
            "RS_outputFileNamePrefix"   :[*NODETYPES.redshift_lops],
            "sopoutput"                 :[*NODETYPES.filecache_nodes]
        }
        try:
            parm = next((i for i in parm_dict if node.type() in parm_dict[i]))
            if p:=node.parm(parm):
                return p
            else:
                raise ValueError(f"Targeted node ({node.name()}) does not have the required parameter: {parm}")
        except ValueError as ve:
            print(ve)
            return False
        except Exception as e:
            print("output_parm:",e)
            return False
        
    def take_parm(node: hou.Node):
        parm_dict = {
            "take":[*NODETYPES.filecache_nodes, NODETYPES.karma_rop, NODETYPES.vray, *NODETYPES.redfshift_rop, *NODETYPES.redshift_lops, NODETYPES.mantra_rop]
        }
        try:
            parm = next((i for i in parm_dict if node.type() in parm_dict[i]))
            if parm:
                return node.parm(parm)
        except:
            return    
        
    def is_valid_top(node: hou.OpNode):
        if NODETYPES.general_type(node):
            topAttribs = {attrib for attrib in dir(NODETYPES) if "_top" in attrib and isinstance(getattr(NODETYPES, attrib),(list,set,))}
            return node.type() in {nodeType for attrib in topAttribs for nodeType in getattr(NODETYPES, attrib, [])}
    
class HUSK:
    class karma:
        hydra = {
            "cpu"                   : "BRAY_HdKarma",
            "xpu"                   : "BRAY_HdKarmaXPU"
        }
        attributes = {
            'camera'                :('camera', pathlib.Path),
            # 'engine'                :('karma:global:engine', str)
        }
        parameters = {
            'output'                :('picture', 'unexpanded_path'),
            # 'camera'                :('camera', pathlib.Path),
            'renderSettingsPrim'    :('primpath', str),
            'engine'                :('engine', str)
        }

    class redshift:
        hydra = {
            "gpu"                   : "HdRedshiftRendererPlugin"
        }
        attributes = {
            'camera'                :('camera', pathlib.Path),

        }
        parameters = {
            'output'                : ('RS_outputFileNamePrefix', 'unexpanded_path')
        }

    class vray:
        hydra = {
            "cpu"                   : "HdVRayRendererPlugin",
            "gpu"                   : "HdVRayRendererPlugin"
        }
        attributes = {
            'camera'                :('camera', pathlib.Path),
            'output'                :('products', pathlib.Path)
        }
        parameters = {

        }
        renderproducts = {
            'output'                : ('productName', pathlib.Path),
        }
    
    class arnold:
        hydra = {
            "cpu"                   : "HdArnoldRendererPlugin",
            "gpu"                   : "HdArnoldRendererPlugin"
        }
        attributes = {
            'camera'                :('camera', pathlib.Path),
            'engine'                : ('arnold:global:render_device', str)
        }
        parameters = {
            'output'                : ('productName', 'unexpanded_path')
        }

    class submitter:
        parameters = {
            "properties"                    : ("properties", bool),
            "procedurals"                   : ("procedurals", bool),
            "engine"                        : ("engine", str),
            "pixelsamples"                  : ("pixel-samples", int),
            "tracetype"                     : ("usd-trace", str),
            "usdtracedirectory"             : ("usd-chrome-file", pathlib.Path),
            "outputprocedurals_toggle"      : ("capture-procedurals", bool),
            "outputprocedurals_directory"   : ("procedurals-capture-directory", pathlib.Path),
            "snapshot_frequency"            : ("snapshot", int),
            "snapshot_savemode"             : ("snapshot-save-mode", str),
            "snapshot_directory"            : ("snapshot-path", pathlib.Path),
            "snapshot_suffix"               : ("snapshot-suffix", str),
            "complexity"                    : ("complexity", str),
            "complexity_custom"             : ("complexity", int),
            "bucketorder"                   : ("bucket-order", str),
            "progressivepasses"             : ("progressive-passes", int),
            "convergencemode"               : ("convergence-mode", str),
            "purpose"                       : ("purpose", str),
            "prerender"                     : ("prerender-script", pathlib.Path),
            "preframe"                      : ("preframe-script", pathlib.Path),
            "postframe"                     : ("postframe-script", pathlib.Path),
            "postrender"                    : ("postrender-script", pathlib.Path),
            "verbose"                       : ("verbose", int),
            "f1"                            : ("frame", int),
            "timelimit"                     : ("timelimit", int),
        }

        exclusion = {
            "complexity" : ["complexity_custom"]
        }

class EXTENSIONS:
    COMPRESSION = ['.gz', '.sc', '.Z']

class RE:
    perFrameSpec    = re.compile(r'\$F[F0-9]*')
    stringFrameSpec = re.compile(r"[^0-9,\-x]+")
    variablemods    = re.compile(r':[htersulga]')
    variablenames   = re.compile(r'\$[A-EG-Z{}]+') 
    backticks       = re.compile(r'(`.*?`)')
    channelRefPath  = re.compile(r'ch.+?\([\'\"](.*?)[\'\"]\)')
    udim            = re.compile(r'(<[udimUDIM]+>)')
    opdef           = re.compile(r'(?i)(opdef)')
    hh              = re.compile(f'(?i)({hou.text.expandString("$HH")})')
    opdrive         = re.compile(r"(?i)Op:")
    rs_aov          = re.compile(r'\$AOV')

class PATHS:
    illegalRegex    = [RE.opdef, RE.hh, RE.opdrive]

class PREFLIGHT:

    config_directory_name = ".gridmarkets"
    user_settings_file_suffix = "_submission_settings.json"
    forbidden_linux_paths = (
        "/proc", "/dev", "/usr", "/var", "/srv", "/sbin", "/opt", "/run", "/root", "/selinux", "/bin", "/data",
        "/lib", "/etc", "/sys", "/tmp", "/home/gmadmin", "/home/gridmarkets", "/local"
    )
    allowed_chars = re.compile(r"[^a-zA-Z0-9_#&,;:=+!@ %^${}()\[\]./\-]")

@dataclass
class TOPS:
    partition_submission_target: str = "Cook_Target"
    
    @staticmethod
    def frame_parms(node: hou.OpNode) -> str:
        if node.type() in NODETYPES.rop_fetch_top:
            return "range"
        else:
            return "f"