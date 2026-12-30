define([
    "dojo/_base/declare",
    "dojo/request",
    "dojo/json",
    "dojo/number",
    "dojo/_base/Color",
    "esri/map",
    "esri/tasks/query",
    "esri/tasks/QueryTask",
    "esri/tasks/Geoprocessor",
    "esri/InfoTemplate",
    "esri/layers/FeatureLayer",
    "esri/symbols/SimpleFillSymbol",
    "esri/symbols/SimpleLineSymbol",
    "esri/symbols/TextSymbol",
    "esri/symbols/PictureMarkerSymbol",
    "esri/renderers/SimpleRenderer",
    "esri/layers/LabelLayer",
    "esri/renderers/ClassBreaksRenderer"
], function (declare, request, JSON, Number, Color, Map, Query, QueryTask, Geoprocessor, InfoTemplate, FeatureLayer, SimpleFillSymbol, SimpleLineSymbol, TextSymbol,
    PictureMarkerSymbol, SimpleRenderer, LabelLayer, ClassBreaksRenderer) {

    var jsTreeRootItems = new Array();
    var layerTree = declare("app.layerTree", null, {
        constructor: function (/*Object*/ args) {

        },
        init: function () {
            getLayerTree();
            _getCannedMaps();
            _getMapSvcLayers();
        },
        getSortedLegendLayerInfos: function () {
            return _sortedLegendLayerInfos;
        },
        doIdentifyTask: function (evt) {
            return _doIdentifyTask(evt);
        },
        uncheckAllLayers: function () {
            _uncheckAllLayers();
        },
        adjustIdentifyLayers: function (layerId, thematicSource) {
            _adjustIdentifyLayers(layerId, thematicSource);
        },
        getMapSvcLayerNumber: function (sMapSvcId) {
            return _getMapSvcLayerNumber(sMapSvcId);
        },
        addLayer: function (featureLayer, layerLabel, typeOfLayer) {
            _addLayer(featureLayer, layerLabel, typeOfLayer);
        },
        updateDataLayerInIdentifyTask: function (layerConfigLayerId, newLayerNumber) {
            _updateDataLayerInIdentifyTask(layerConfigLayerId, newLayerNumber);
        },
        createItemNode: function (nodeId, nodeTitle) {
            _createItemNode(nodeId, nodeTitle);
        },
        createRootNode: function () {
            _createRootNode();
        },
        setApplyToAllDefaults: function (thematicSource, symbology, typeOfBreaks) {
            // T=Census Tract, C=County, S=State
            _applyToAllThematicSource = thematicSource;
            // N=National, R=Regional, G=Grantee Jurisdiction
            _applyToAllSymbologyCode = symbology;
            // N=Natural Breaks, E=Equal Intervals, G=Geometrical Intervals,
            // Q=Quantiles, C=Custom
            _applyToAllTypeOfBreaks = typeOfBreaks;
        },
        // part of 544
        getVisibleLayerConfig: function (layerId) {
            return _getVisibleLayerConfig(layerId);
        },
        // pass $(#x) for node where x is the id of the node
        check: function (node) {
            _check(node);
        },
        // pass $(#x) for node where x is the id of the node
        uncheck: function (node) {
            _uncheck(node);
        },        
        // pass $(#x) for node where x is the id of the node
        isChecked: function (node) {
            return _isChecked(node);
        },
        // pass $(#x) for node where x is the id of the node
        getLayerLabel: function (node) {
            return jQuery.jstree._reference("#layerTreeDiv").get_text(node);
        },
        getLayerIconPath: function (id) {
            var sURLPath = $("#layerTreeDiv").find("#" + id + " > a > ins.jstree-icon").css("background-image");
            // Chrome removes the quotes for us, while others do not
            // e.g. url("blah")
            sURLPath = sURLPath.replace("\"", "");  // remove first
            sURLPath = sURLPath.replace("\"", "");  // remove last
            return sURLPath.substring(4, sURLPath.length - 1);
        },
        showLayerConfig: function (node, bShow) {
            _showLayerConfig(node, bShow);
        },
        setLayerConfigNode: function (node) {
            _layerConfigNode = node;
        },
        initLayerConfigTimer: function () {
            _initLayerConfigTimer();
        }

    });

    function getLayerTree() {
        $.getJSON("https://" + serverHost + "/CpdWebServicesJs/Config/DataService/layertree",
        function (json) {
            createJSTrees(json);
        })
    .fail(
        function (jqXHR, textStatus, err) {
            var error = textStatus + ", " + err;
            alert("LayerTree: Request Failed: " + error);
        });
    }

    function createJSTrees(jsonData) {
        $.jstree._themes = "Content/themes/";
        layerJSTree = $("#layerTreeDiv").jstree({
            // In order to prevent users from checking a group we need to use the
            // "types" plugin.  The documentation for jsTree is utter garbage, but
            // you MUST include the "valid_children piece below with the "group"
            // type, and you must include "types" in the "plugins" section at the
            // bottom of this section.
            valid_children: ["group"],
            "types": {
                "types": {
                    "group": {
                        "check_node": function (node) {
                            _uncheckChildLayers(node);
                            return false;
                        },
                        "uncheck_node": function (node) {
                            _uncheckChildLayers(node);
                            return true;
                        },
                        // Called when the user clicks on the label for the node (i.e. NOT the
                        // checkbox).  We are making it toggle the checkbox for leaf nodes, but
                        // making it uncheck group nodes.
                        "select_node": function (node) {
                            _uncheckChildLayers(node);
                            return true;
                        }
                    },
                    "default": { // Override default functionality
                        "check_node": function (node) {
                            _showLayer(node, true);
                            return true;
                        },
                        "uncheck_node": function (node) {
                            _showLayer(node, false);
                            return true;
                        },
                        // Called when the user clicks on the label for the node (i.e. NOT the
                        // checkbox).  When not in config mode, we are making it toggle the
                        // checkbox for leaf nodes, but making it uncheck group nodes.  Otherwise
                        // we make sure the layer is checked, and show the config screen.
                        "select_node": function (node) {
                            if (_isInConfigMode) {
                                if (_isChecked(node))
                                    _showLayerConfig(node, true);
                                else {
                                    _check(node);
                                    _layerConfigNode = node;
                                    // start a timer to give the layer time to appear,
                                    // THEN show the configuration screen. Otherwise,
                                    // the code in _showConfigWindow explodes.
                                    _initLayerConfigTimer();
                                }
                                return true;
                            }
                            if (_isChecked(node))
                                _uncheck(node);
                            else
                                _check(node);
                            return true;
                        }
                    }
                }
            },
            "themes": {
                "theme": "default",
                "dots": false
            },
            "json_data": {
                "data": jsonData
            },
            "core": {
                "animation": 0
            },
            // Note the inclusion of "contextmenu" in the "plugins" section below as well.
            "contextmenu": {
                "show_at_node": false,
                "select_node" : false,  // do not set to true or will screw up select_node stuff
                "items": customContextMenu
            },
            "plugins": ["themes", "json_data", "checkbox", "ui", "types", "contextmenu", "crrm"],
            "checkbox": {
                "checked_parent_open": true  // this mode ties child/parent checking together
                //"two_state": true          // this mode breaks the child/parent checking ties
            }
        }).on('loaded.jstree', function () {
            // Place anything here you need to run right after the tree is initially loaded.

            // *****************************************************************
            // *****************************************************************
            // *****************************************************************
            //TODO: For performance reasons, instead of traversing all the nodes
            // here, we need to alter ConfigDataCon.GetLayerTree in the
            // CpdWebServicesJs project to set the type of the group nodes to
            // "group" while the JSON for the tree is being built!!!
            // Remove this comment, and comment out the code below when that
            // is done!
            // *****************************************************************
            // *****************************************************************
            // *****************************************************************
            // at this stage all nodes are unchecked, so we can do this to get
            // all nodes:
            $("#layerTreeDiv").find(".jstree-unchecked").each(function () {
                if ($(this).attr("id") == null) {
                    //alert("found a group");
                    $.jstree._reference('#layerTreeDiv').set_type("group", $(this));
                }
            });
        });

        $("#layerTreeDiv").bind("hover_node.jstree", function (e, data) {
            //alert(data.rslt.obj.attr("id"));
            var hoverNode = data.rslt.obj;
            if (_isLeafNode(hoverNode)) {
                _hoverNodeId = data.rslt.obj.attr("id");
                _oldLabel = jQuery.jstree._reference("#layerTreeDiv").get_text(hoverNode);
                if (_isChecked(hoverNode)) {
                    // start a timer which will set the title of the hovered node
                    // to something that includes a way to invoke the config.
                    _hoverTimer = setTimeout(function () {
                        _onHoverTimer()
                    }, 1000);
                }
            }
            else {
                _hoverNodeId = null;
                _oldLabel = null;
            }
        });

        $("#layerTreeDiv").bind("dehover_node.jstree", function (e, data) {
            _isInConfigMode = false;
            clearTimeout(_hoverTimer);
            //alert(data.rslt.obj.attr("id"));
            var node = data.rslt.obj;
            if (_isLeafNode(node))
                jQuery.jstree._reference("#layerTreeDiv").set_text(node, _oldLabel);
        });

        // Used to show the layer config screen once the layer has had time to render.
        var _layerConfigTimer = null;
        var _layerConfigNode = null;

        // Starts a timer which will cause the layer config screen to appear.
        function _initLayerConfigTimer() {
            _layerConfigTimer = setTimeout(function () {
                _onLayerConfigTimer()
            }, 1000);
        }

        // Responds to the _layerConfigTimer timer, and shows the layer config screen.
        function _onLayerConfigTimer() {
            clearTimeout(_layerConfigTimer);
            _showLayerConfig(_layerConfigNode, true);
        }

        function customContextMenu(node) {
            if (!_isLeafNode(node))
                return;
            var items = {
                show: {
                    label: "Show Layer",
                    action: function () {
                        _check(node);
                    }
                },
                hide: {
                    label: "Hide Layer",
                    action: function () {
                        _uncheck(node);
                    }
                },
                configure: {
                    label: "Layer Settings",
                    action: function () {
                        if (_isChecked(node))
                            _showLayerConfig(node, true);
                        else {
                            _check(node);
                            _layerConfigNode = node;
                            // start a timer to give the layer time to appear,
                            // THEN show the configuration screen. Otherwise,
                            // the code in _showConfigWindow explodes.
                            _initLayerConfigTimer();
                        }
                    }
                }
            };
            return items;
        }
    }

    function _createRootNode() {
        // The "attr" can NOT have "id" otherwise _isLeafNode function will set this node as a leaf node.
        // A leaf node will have "layter setting" hover function. So set a "name" in the "attr".
        $("#layerTreeDiv").jstree("create", $("#Other"), "after", { "attr": { "name": "uploadLayers" }, "data": { "icon": "", "title": "Uploaded Layers" } }, false, true);

        //Get the created node by jQuery name attribute
        var snode = $("[name='uploadLayers']");

        //The root node must be a "group" type to prevent the check/uncheck action
        //The "group" type was defined in the jstree initialization. so this line will make the root node uncheckable
        $.jstree._reference('#layerTreeDiv').set_type("group", snode);
    }

    function _createItemNode(nodeId, nodeTitle) {
        //Get the parent node
        var snode = $("[name='uploadLayers']");

        // This node must have "id" in attr. _isLeafNode will set this node as a leaf node which is able to be turn on/off
        // In additon, set a "class" value "jstree-checked" to make the default checkbox checked.
        $("#layerTreeDiv").jstree("create", snode, "last", { "attr": { "id": nodeId, "class": "jstree-checked" }, "children": [], "data": { "icon": ".\/images\/icons\/layer_point.png", "title": nodeTitle } }, false, true);

    }

    // returns true for parent nodes (i.e. non-leaf nodes).
    function _isGroup(node) {
        return ("group" == $.jstree._reference('#layerTreeDiv')._get_type(node));
    }

    // Used to epose the layer configure stuff for the node the user is hovering over.
    var _hoverNodeId = null;        // Id of leaf node being hovered over
    var _oldLabel = null;           // lable of leaf node being hovered over
    var _hoverTimer = null;         // 2 sec. timer
    var _isInConfigMode = false;    // true if timer above goes off, and until user
                                    // dehovers, clicks to configure, etc.

    // Called when the user hovers over a leaf node for 2 seconds.  Will set the
    // leaf node into "config mode" so when the user clicks the label the
    // layer config stuff will be shown.
    function _onHoverTimer() {
        //alert('timer');
        _isInConfigMode = true;
        clearTimeout(_hoverTimer);
        if (_hoverNodeId == null)
            return;
        var hoverNode = $("#" + _hoverNodeId);
        if (hoverNode == null)
            return;
        jQuery.jstree._reference("#layerTreeDiv").set_text(hoverNode, _oldLabel + " (Click for Settings)");
    }

    // Unchecks any (immediate) child nodes under the parentNode (i.e. group)
    // node passed in.
    function _uncheckChildLayers(parentNode) {
        var children = _getChildren(parentNode);
        if (children) {
            var kidNode = null;
            for (var i = 0; i < children.length; i++) {
                kidNode = children[i];
                    _uncheck(kidNode);
            }
        }
    }

    // Returns any (immediate) child nodes under the parentNode (i.e. group)
    // node passed in.
    function _getChildren(parentNode) {
        var children = jQuery.jstree._reference("#layerTreeDiv")._get_children(parentNode);
        return children;
    }

    // Sets the icon for the clear button on the Layers widget to unchecked, and
    // unchecks any layer nodes that are checked (which will cause their group
    // nodes to become unchecked with the last child that gets unchecked).
    function _uncheckAllLayers() {
        //$("#idUncheckAllBtn").attr("src", "./images/unchecked.png");
        if (_sortedLegendLayerInfos != null && _sortedLegendLayerInfos.length > 0) {
            var i = 0;
            var node = null;
            var nodeId = null;
            while (i < _sortedLegendLayerInfos.length) {
                nodeId = "#" + _sortedLegendLayerInfos[i].layer.id;
                node = $(nodeId);
                _uncheck(node);
                i++;
            }
        }
    }

    // Helper function
    function _uncheck(node) {
        jQuery.jstree._reference($("#layerTreeDiv")).uncheck_node(node);
    }

    // Helper function
    function _check(node) {
        //$("#idUncheckAllBtn").attr("src", "./images/checked.png");
        jQuery.jstree._reference($("#layerTreeDiv")).check_node(node);
    }

    // Will show/hide the layer config for the associated node in the tree.  Pass
    // true for bShow if you want to make the layer config visible.
    function _showLayerConfig(node, bShow) {
        if (node == null)
            return;

        var layerId = node.attr("id");
        if (layerId == null)
            return;

        //Get the selected layer
        for (var j = 0; j < map.graphicsLayerIds.length; j++) {
            if (map.graphicsLayerIds[j] == layerId) {
                activeLayer = map.getLayer(map.graphicsLayerIds[j]);
                break;
            }
        }

        //Get the layer configuration data
        // ********************************************************************
        // CAUTION!  We are using the object returned from the layerConfigs
        // service to manage the (visible) layers.  That means we are changing
        // and storing data in those objects, so if we make another call to the
        // layerConfigs service here we will wipe out those changes!  That means
        // we cannot use this code here:
        //var layerConfigUrl = "https://" + serverHost + "/CpdWebServicesJs/Config/DataService/layerConfigs/" + layerId;
        //$.getJSON(layerConfigUrl,
        //    function (data) {
        //        activeLayerConfigData = data;
        //        _showConfigWindow(activeLayerConfigData, activeLayer, bShow);
        //    })
        //.fail(
        //    function (jqXHR, textStatus, err) {
        //        var error = textStatus + ", " + err;
        //        alert("Get layer configuration: Request Failed: " + error);
        //    });
        // ********************************************************************
        // instead, we just need to get the layer configuration data we already
        // have for the layer from _sortedLegendLayerInfos array.
        // ********************************************************************
        activeLayerConfigData = _getVisibleLayerConfig(layerId);

        _showConfigWindow(activeLayerConfigData, activeLayer, bShow);
    }

    function _showConfigWindow(layerConfigData, theLayer, bShow) {
        if (layerConfig == null)
            return;

        layerConfig.ShowLayerConfig(layerConfigData, theLayer);

        $("#layerconfigContainer").css('zIndex', ++zOrder);
        if (bShow)
            $("#layerconfigContainer").show();
        else
            $("#layerconfigContainer").hide();
    }

    // Will show/hide the layer for the associated node in the tree, and turn on/off
    // the associated IdentifyTask for the "layerId" if _bIdentifyOnlyVisibleLayers
    // is true.  Pass true for bShow if you want to make the layer visible.
    function _showLayer(node, bShow) {
        // ******************************************************************
        // CAUTION!  Do not call $("#idInfoWindow").hide(); or it breaks the
        // InfoWindow permanently!  Use this instead:
        infoPopup.hide();
        // ******************************************************************
        $("#layerconfigContainer").hide();

        if (node == null || !_isLeafNode(node))
            return;
        if (node.attr == null) {
            // Ooops - we got a layer which is already not visible, so we can ignore it
            return;
        }
        var layerId = node.attr("id");
        if (layerId == null)
            return;
        //alert("in _showLayer node: " + layerId + " bShow:" + bShow);
        var bFound = false;
        var j = 0;
        // Note: a while statement has a logarithmic running time which is better
        // than looping through all N records needlessly every time, so we use
        // that instead of a for-loop here.
        while (j < map.graphicsLayerIds.length && !bFound) {
            if (map.graphicsLayerIds[j] == layerId) {
                var layer = map.getLayer(map.graphicsLayerIds[j]);
                var lableLayer = map.getLayer(map.graphicsLayerIds[j] + _labelLayerTag);
                if (bShow) {
                    layer.show();
                    if (lableLayer != null)
                        lableLayer.show();
                    showWidget("legendContainer");
                    var sMapSvcId = _treeLayerIdToMapSvcId[layerId];
					// note: this deals with layers added via upload
                    if (sMapSvcId == undefined || sMapSvcId == null)
                        return;
                    var s = _getMapSvcLayerName(sMapSvcId);
                    _initInfoTemplate(s);
                    var layerConfigData = _getVisibleLayerConfig(layerId);
                    _adjustIdentifyLayers(layerId, layerConfigData.ThematicSource);
                }
                else {
                    layer.hide();
                    if (lableLayer != null)
                        lableLayer.hide();
                    _removeIdentifyLayers(layerId);
                }
                bFound = true;
            }
            j++;
        }

        // If we don't check bShow here, it can cause a MAJOR performance issue
        // when the user unchecks a group which has a large set of layers in it,
        // and they haven't turned each layer on individually yet.  This is because
        // the uncheck function tries to hide the layer - even though it has
        // never been shown or added yet.  Essentially, we only want to add the
        // layer when the user checks the checkbox for it.
        if (!bFound && bShow) {
            _addMapLayerToTree(layerId, bShow);
            showWidget("legendContainer");
        }
    }

    function _getVisibleLayerConfig(layerId) {
        if (_sortedLegendLayerInfos != null && _sortedLegendLayerInfos.length > 0) {
            var i = 0;
            while (i < _sortedLegendLayerInfos.length) {
                if (_sortedLegendLayerInfos[i].layer.id == layerId) {
                    return _sortedLegendLayerInfos[i].config;
                }
                i++;
            }
        }
        return null;
    }

    // part of 544
    function _getVisibleLayerConfig2(sMapSvcId) {
        if (_sortedLegendLayerInfos != null && _sortedLegendLayerInfos.length > 0) {
            var i = 0;
            while (i < _sortedLegendLayerInfos.length) {
                // part of 487 (upload layers do not have a .config)
                if (_sortedLegendLayerInfos[i].config!=null && _sortedLegendLayerInfos[i].config.MapSvcId == sMapSvcId) {
                    return _sortedLegendLayerInfos[i].config;
                }
                i++;
            }
        }
        return null;
    }

    // Removes the Tract, County, and State layers for the layerId passed in from
    // the identify stuff.
    function _removeIdentifyLayers(layerId) {
        if (_bIdentifyOnlyVisibleLayers) {
            // remove County
            _useLayerIdInIdentifyTasks(layerId, false, true, false);
            // remove State
            _useLayerIdInIdentifyTasks(layerId, false, false, true);
            // remove regular
            _useLayerIdInIdentifyTasks(layerId, false, false, false);
        }
    }

    // Removes the Tract, County, and State layers for the layerId passed in from
    // the identify stuff, then adds the right one back in.
    function _adjustIdentifyLayers(layerId, thematicSource) {
        if (_bIdentifyOnlyVisibleLayers) {
            _removeIdentifyLayers(layerId);
            var bUseCounty = (thematicSource == "C");
            var bUseState = (thematicSource == "S");
            _useLayerIdInIdentifyTasks(layerId, true, bUseCounty, bUseState);
        }
    }

    function _isLeafNode(node) {
        // Note: do NOT check _getChildren(node)==null here since all nodes
        // have some kind of children.
        return (node!=null && node.attr!=null && node.attr('id')!==undefined);
    }

    // Returns true if the node is a leaf node, and it is checked, or if node
    // is a group node, and any of its children are checked.
    function _isChecked(node) {
        if (node == null)
            return false;
        // This is for leaf nodes and group nodes which are (actually) checked.
        if (jQuery.jstree._reference($("#layerTreeDiv")).is_checked(node))
            return true;
        // This is for group nodes which are "partially" checked.
        if (_isChildChecked(node))
            return true;
        return false;
    }

    // Since there is no is_indetermined function from jsTree for that odd
    // undetermined "half" checked state of group nodes, and is_checked()
    // returns false in those cases, we have to roll our own.  Will do a
    // non-recursive depth first search.
    function _isChildChecked(node) {
        var children = _getChildren(node)
        if (children) {
            var kidNode, grandchild, greatgrandchild, greatgreatgrandchild, greatgreatgreatgrandchild;
            var grandchildren, greatgrandchildren, greatgreatgrandchildren, greatgreatgreatgrandchildren;
            var i, n, j, k, m;
            for (i = 0; i < children.length; i++) {
                kidNode = children[i];
                // Note: for effeciency's sake we use the API call directly and do NOT call _isChecked here!
                if (jQuery.jstree._reference($("#layerTreeDiv")).is_checked(kidNode))
                    return true;
                // Instead of using recursion (which is inefficient, hard to debug, etc.),
                // we're manually adding support for up 5 more levels deep here.
                grandchildren = _getChildren(kidNode);
                if (grandchildren) {
                    for (n = 0; n < grandchildren.length; n++) {
                        grandchild = grandchildren[n];
                        // Note: for effeciency's sake we use the API call directly and do NOT call _isChecked here!
                        if (jQuery.jstree._reference($("#layerTreeDiv")).is_checked(grandchild))
                            return true;
                        greatgrandchildren = _getChildren(grandchild);
                        if (greatgrandchildren) {
                            for (j = 0; j < greatgrandchildren.length; j++) {
                                greatgrandchild = greatgrandchildren[j];
                                // Note: for effeciency's sake we use the API call directly and do NOT call _isChecked here!
                                if (jQuery.jstree._reference($("#layerTreeDiv")).is_checked(greatgrandchild))
                                    return true;
                                greatgreatgrandchildren = _getChildren(greatgrandchild);
                                if (greatgreatgrandchildren) {
                                    for (k = 0; k < greatgreatgrandchildren.length; k++) {
                                        greatgreatgrandchild = greatgrandchildren[k];
                                        // Note: for effeciency's sake we use the API call directly and do NOT call _isChecked here!
                                        if (jQuery.jstree._reference($("#layerTreeDiv")).is_checked(greatgreatgrandchild))
                                            return true;
                                        greatgreatgreatgrandchildren = _getChildren(greatgreatgrandchild);
                                        if (greatgreatgreatgrandchildren) {
                                            for (m = 0; m < greatgreatgreatgrandchildren.length; m++) {
                                                greatgreatgreatgrandchild = greatgreatgrandchildren[m];
                                                // Note: for effeciency's sake we use the API call directly and do NOT call _isChecked here!
                                                if (jQuery.jstree._reference($("#layerTreeDiv")).is_checked(greatgreatgreatgrandchild))
                                                    return true;
                                            }
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
        return false;
    }

    function _addMapLayerToTree(layerId, bShow) {
        var layerConfigUrl = "https://" + serverHost + "/CpdWebServicesJs/Config/DataService/layerConfigs/" + layerId;
        $.getJSON(layerConfigUrl,
            function (data) {
                _getLayerRenderer(data, bShow);
            })
        .fail(
            function (jqXHR, textStatus, err) {
                var error = textStatus + ", " + err;
                alert("_addMapLayerToTree: Request Failed: " + error);
            });
    }

    // These are used to sort the items in the Legend, and force the thematic
    // layers to appear on the bottom of the Legend and the view stack, followed
    // by fill layers on top of thematic, and outline on top of fill, and
    // point on top of outline, and text on top of point (note: to change the order
    // see the notes/code in _sortLegendItems).
    var _thematicLayers = [];
    var _outlineLayers = [];
    var _pointLayers = [];
    var _fillLayers = [];
    var _textLayers = [];
    var _sortedLegendLayerInfos = [];

    // A map of unique LAYER_ID's from the cpdmaps_layers_config table to
    // their associated MAP_SVC_ID in the cpdmaps_map_service_layer table.
    // e.g. _treeLayerIdToMapSvcId["RaceAsian"] = { MapSvcId:"Demographic" }
    var _treeLayerIdToMapSvcId = {};

    // This will be appended to the layer id for the layer in the tree, and
    // will be used to create a LabelLayer for the featureLayer we create.
    // Is needed so we can show/hide the LabelLayer along with the featureLayer.
    var _labelLayerTag = "___LabelLayer";

    var _applyToAllSymbologyCode = "N";     // use National data
    var _applyToAllThematicSource = "T";    // at the Census Tract level
    var _applyToAllTypeOfBreaks = "N";      // with Natural Breaks
    var gp = new Geoprocessor(gpClassBreaksUrl);

    //New requirement for the linitial map load
    //Get classbreaks information for initial national data by calling SOE
    //instead of from the database table
    function setParametersForSOE(layerUrl, typeOfBreaks, attrField, numberOfBreaks, allowNegatives) {
        var url = layerUrl.substring("https://".length + 1, layerUrl.length);
        var nu = url.indexOf("/");
        var nu_url = url.substring(nu, url.length);
        var newLayerUrl = "https://" + serverHost + nu_url;
        // For development purposes, we can test against the development server egis.hud.gov
        if (serverHost == "localhost"){
            newLayerUrl = "https://egis.hud.gov" + nu_url;
        }
        var n = newLayerUrl.lastIndexOf("/");
        var newUrl = newLayerUrl.substring(0, n + 1)
        var layerNumber = newLayerUrl.substring(n + 1, newLayerUrl.length);

        newUrl += soeClassBreaksUrl;
        newUrl += "layer=" + layerNumber;
        newUrl += "&type=" + _getBreaksNameFromCode(typeOfBreaks);
        newUrl += "&field=" + attrField;
        newUrl += "&breaks=" + numberOfBreaks;
        newUrl += "&negatives=" + allowNegatives;
        newUrl += "&f=pjson";
        return newUrl;
    }

    //New requirement for SOE cloud ready -- now using GP Service
    //New requirement for the linitial map load
    //Get classbreaks information for initial national data by calling SOE
    //instead of from the database table
    function setParametersForSOEGPService(layerUrl, typeOfBreaks, attrField, numberOfBreaks, allowNegatives) {
        return {
            "fromApp": JSON.stringify({
                'layerUrl': layerUrl,
                'type': _getBreaksNameFromCode(typeOfBreaks),
                'field': attrField,
                'breaks': numberOfBreaks,
                'negatives': allowNegatives,
                'f': 'json'
            })
        };
    }

    function _getLayerRenderer(layerConfigData, bShow) {
        var rendererConfigUrl = "https://" + serverHost + "/CpdWebServicesJs/Config/DataService/layerRenderer/" + layerConfigData.LayerId;
        _treeLayerIdToMapSvcId[layerConfigData.LayerId] = layerConfigData.MapSvcId;
        if (_bIdentifyOnlyVisibleLayers)
            _adjustIdentifyLayers(layerConfigData.LayerId, layerConfigData.ThematicSource);

        $.getJSON(rendererConfigUrl,
            function (renderData) {
                if (renderData.RendererType == "Category") {
                    var catBreaksUrl = "https://" + serverHost + "/CpdWebServicesJs/Config/DataService/layerClassBreaks/" + layerConfigData.LayerId;
                    $.getJSON(catBreaksUrl,
                        function (categoryBreaks) {
                            _finishAddingLayerRenderer(renderData, layerConfigData, bShow, categoryBreaks);
                        })
                    .fail(
                        function (jqXHR, textStatus, err) {
                            var error = textStatus + ", " + err;
                            alert("_getCatBreaks: Request Failed: " + error);
                        });
                }
                else if (renderData.RendererType == "Thematic" && (layerConfigData.ConfigType == "TSC" || layerConfigData.ConfigType == "TC")) {
                    var feaLayer = _createFeatLayer(layerConfigData, bShow);
                    //Call SOE to get class breaks
                    //New requirement for SOE cloud ready -- now using GP Service
                    var gpJobComplete = function (jobinfo) {
                        var gpTask = gp.getResultData(jobinfo.jobId, 'Output');
                        gpTask.then(function (result) {
                            renderData.ClassBreak1 = result.value[0].MinValue;
                            renderData.ClassBreak2 = result.value[1].MinValue;
                            renderData.ClassBreak3 = result.value[2].MinValue;
                            renderData.ClassBreak4 = result.value[3].MinValue;
                            renderData.ClassBreak5 = result.value[4].MinValue;
                            renderData.ClassBreak1Label = renderData.PrefixUnits + _formatNumber(result.value[0].MinValue) + "-" + renderData.PrefixUnits + _formatNumber(result.value[1].MinValue) + renderData.PostfixUnits;
                            renderData.ClassBreak2Label = renderData.PrefixUnits + _formatNumber(result.value[1].MinValue) + "-" + renderData.PrefixUnits + _formatNumber(result.value[2].MinValue) + renderData.PostfixUnits;
                            renderData.ClassBreak3Label = renderData.PrefixUnits + _formatNumber(result.value[2].MinValue) + "-" + renderData.PrefixUnits + _formatNumber(result.value[3].MinValue) + renderData.PostfixUnits;
                            renderData.ClassBreak4Label = renderData.PrefixUnits + _formatNumber(result.value[3].MinValue) + "-" + renderData.PrefixUnits + _formatNumber(result.value[4].MinValue) + renderData.PostfixUnits;
                            renderData.ClassBreak5Label = ">" + renderData.PrefixUnits + _formatNumber(result.value[4].MinValue) + renderData.PostfixUnits;
                            _finishAddingLayerRenderer(renderData, layerConfigData, bShow, null);
                        });
                    }
                    var gpJobStatus = function (jobinfo) {
                        var jobstatus = '';
                        switch (jobinfo.jobStatus) {
                            case 'esriJobSubmitted':
                                jobstatus = 'Submitted...';
                                break;
                            case 'esriJobExecuting':
                                jobstatus = 'Executing...';
                                break;
                            case 'esriJobSucceeded':
                                jobstatus = 'Succeeded';
                                break;
                        }
                        console.log("Class breaks GP Service status for the initial National data: " + jobstatus);
                    }
                    var gpJobFailed = function (error) {
                        console.log("Issues when calling Class breaks GP Service: " + error);
                        alert("_getLayerRenderer: Classbreaks SOE Failed: " + error);
                    }
                    var params = setParametersForSOEGPService(feaLayer.url, layerConfigData.TypeOfBreaks, renderData.Field, layerConfigData.NumberOfBreaks, renderData.AllowNegatives);
                    gp.submitJob(params, gpJobComplete, gpJobStatus, gpJobFailed);
                }
                else {
                    _finishAddingLayerRenderer(renderData, layerConfigData, bShow, null);
                }
            })
        .fail(
            function (jqXHR, textStatus, err) {
                var error = textStatus + ", " + err;
                alert("_getLayerRenderer: Request Failed: " + error);
            });
    }

    function _finishAddingLayerRenderer(renderData, layerConfigData, bShow, categoryBreaks) {
        var layerIdx = 0;
        var featLayer = _createFeatLayer(layerConfigData, bShow);
        var bNeedToQueryBreaks = false;
        if (renderData.RendererType == "Thematic") {
            if (layerConfigData.ConfigType == "TSC") {
                layerConfigData.ThematicSource = _applyToAllThematicSource;
                layerConfigData.SymbologyCode = _applyToAllSymbologyCode;
                layerConfigData.TypeOfBreaks = _applyToAllTypeOfBreaks;
            }
            // first we'll create a default renderer, then query if needed.
            var thematicRenderer = _createClassBreaksRenderer(renderData);
            if (_applyToAllThematicSource != "T" && layerConfigData.ConfigType == "TSC")
                bNeedToQueryBreaks = true;
            if ((_applyToAllSymbologyCode != "N" || _applyToAllTypeOfBreaks != "N") &&
                search != null && search.getCurrentGranteeGraphic() != null &&
                layerConfigData.ConfigType == "TSC")
                bNeedToQueryBreaks = true;
            featLayer.setRenderer(thematicRenderer);
            _thematicLayers.push(layerConfigData.Label);
            // this makes thematic layers appear at the bottom of the view stack.
            layerIdx = _thematicLayers.length;
            layerConfigData.AllowNegatives = renderData.AllowNegatives;
            // note the use of .extend to get a copy instead of operating on the original.
            _nationalThematicBreaks[layerConfigData.LayerId] = jQuery.extend(true, {}, thematicRenderer.infos);
            //TODO: set these only if the thematic source matches, or when we do a query
            // so we can prevent doing lookups later if possible.
            // note the use of .extend to get a copy instead of operating on the original.
            _regionalThematicBreaks[layerConfigData.LayerId] = jQuery.extend(true, {}, thematicRenderer.infos);
            //TODO: set these only if the thematic source matches, or when we do a query
            // so we can prevent doing lookups later if possible.
            // note the use of .extend to get a copy instead of operating on the original.
            _granteeThematicBreaks[layerConfigData.LayerId] = jQuery.extend(true, {}, thematicRenderer.infos);
        }
        else if (renderData.RendererType == "Category") {
            // first we'll create a default renderer, then query if needed.
            var thematicRenderer = _createCategoryClassBreaksRenderer(renderData, categoryBreaks);
            featLayer.setRenderer(thematicRenderer);
            _thematicLayers.push(layerConfigData.Label);
            // this makes thematic layers appear at the bottom of the view stack.
            layerIdx = _thematicLayers.length;
            layerConfigData.AllowNegatives = renderData.AllowNegatives;
            // note the use of .extend to get a copy instead of operating on the original.
            _nationalThematicBreaks[layerConfigData.LayerId] = jQuery.extend(true, {}, thematicRenderer.infos);
            //TODO: set these only if the thematic source matches, or when we do a query
            // so we can prevent doing lookups later if possible.
            // note the use of .extend to get a copy instead of operating on the original.
            _regionalThematicBreaks[layerConfigData.LayerId] = jQuery.extend(true, {}, thematicRenderer.infos);
            //TODO: set these only if the thematic source matches, or when we do a query
            // so we can prevent doing lookups later if possible.
            // note the use of .extend to get a copy instead of operating on the original.
            _granteeThematicBreaks[layerConfigData.LayerId] = jQuery.extend(true, {}, thematicRenderer.infos);
        }
        else if (renderData.RendererType == "Fill") {
            featLayer.setRenderer(_createFillRenderer(renderData));
            _fillLayers.push(layerConfigData.Label);
            // this makes fill layers appear above thematic layers in the view stack.
            layerIdx = _thematicLayers.length + _fillLayers.length;
        }
        else if (renderData.RendererType == "Line") {
            featLayer.setRenderer(_createLineRenderer(renderData));
            _outlineLayers.push(layerConfigData.Label);
            // this makes outline layers appear above fill layers in the view stack.
            layerIdx = _thematicLayers.length + _fillLayers.length + _outlineLayers.length;
        }
        else if (renderData.RendererType == "Outline") {
            featLayer.setRenderer(_createOutlineRenderer(renderData));
            _outlineLayers.push(layerConfigData.Label);
            // this makes outline layers appear above fill layers in the view stack.
            layerIdx = _thematicLayers.length + _fillLayers.length + _outlineLayers.length;
        }
        else if (renderData.RendererType == "Point") {
            featLayer.setRenderer(_createPointRenderer(renderData));
            _pointLayers.push(layerConfigData.Label);
            // this makes point layers appear above outline layers in the view stack.
            layerIdx = _thematicLayers.length + _fillLayers.length + _outlineLayers.length + _pointLayers.length;
        }
        else if (renderData.RendererType == "Text") {
            // ******************************************************
            // Text layers are odd in that we create a feature layer
            // for them (with essentially a blank renderer), AND a
            // label layer for them (see further below for that).
            // ******************************************************
            featLayer.setRenderer(_createTextRenderer(renderData));
            _textLayers.push(layerConfigData.Label);
            // this makes text layers appear above point layers in the view stack.
            layerIdx = _thematicLayers.length + _fillLayers.length + _outlineLayers.length + _pointLayers.length + _textLayers.length;
        }

        legendLayerInfos.push({ layer: featLayer, title: layerConfigData.Label, config: layerConfigData });

        var tempHook = dojo.connect(featLayer, "onUpdateEnd", function () {
            showWaitCursor(false);
            // make sure grantee polygon is on top
            if (search != null)
                search.reorderGranteePolygonLayer(_thematicLayers.length + _fillLayers.length + _outlineLayers.length);
            // Disconnect so this doesn't run again in the next onUpdateEnd
            dojo.disconnect(tempHook);
            tempHook = null;
        });
        var tempHook2 = dojo.connect(featLayer, "onUpdateStart", function () {
            showWaitCursor(true);
            dojo.disconnect(tempHook2);
            tempHook2 = null;
        });

        // note: this must be before _queryBreaks!
        layerConfigData.PrefixUnits = renderData.PrefixUnits;
        layerConfigData.PostfixUnits = renderData.PostfixUnits;

        if (bNeedToQueryBreaks) {
            _queryBreaks(featLayer, layerIdx, bShow, layerConfigData, renderData);
            return;
        }

        _finishAddingLayer(featLayer, layerIdx, bShow, layerConfigData, renderData);
    }

    // Note that this is different than layerConfig._doEACodeQuery
    function _doEACodeQuery(layerConfigData, layer, sDataField, layerIdx, bShow, renderData) {
        if (layerConfigData == null || search == null)
            return;
        if (search.getCurrentGranteeGraphic() == null) {
            alert(sPleaseChooseAGrantee);
            return;
        }
        var sQueryParameter = "";
        var sUOGID = search.getCurrentGranteeGraphic().attributes["UOGID"];
        var sGType = search.getCurrentGranteeType().toLowerCase();
        if (sGType == "cdbg")
            sQueryParameter = "CDBGUOGID=";
        else if (sGType == "esg")
            sQueryParameter = "ESGUOGID=";
        else if (sGType == "home")
            sQueryParameter = "HOMEUOGID=";
        else if (sGType == "hopwa")
            sQueryParameter = "HOPWAUOGID=";
        else if (sGType == "uglg") {
            sUOGID = search.getCurrentGranteeGraphic().attributes["UGLGKEY"];
            sQueryParameter = "UGLGKEY=";
        }
        else {
            // is CoC - not currently supported
            //TODO: fix this once HUD adds support for CoC Natural Breaks.
        }
        if (sUOGID == null || sUOGID.length == 0 || sUOGID.toLowerCase() == "null") {
            alert("Sorry, there was an issue retrieving the EACODE - please try again.");
            return;
        }
        sQueryParameter += "'" + sUOGID + "'";

        // for some reason this explodes without the "esri.tasks." part.
        var query = new esri.tasks.Query();
        query.returnGeometry = false;
        query.outSpatialReference = map.spatialReference;
        query.outFields = ["EACODE", sDataField];
        query.where = sQueryParameter;

        // for some reason this explodes without the "esri.tasks." part.
        var queryTask = new esri.tasks.QueryTask(layer.url);
        showWaitCursor(true);
        queryTask.execute(query,
            function (results) {
                //var sResults = "";
                var sEACODE = null;
                var saEACODEs = [];
                var graphic = null;
                var att = null;
                var featureAttributes = null;
                var idx = -1;
                for (var j = 0; j < results.features.length; j++) {
                    graphic = results.features[j];
                    featureAttributes = graphic.attributes;
                    if (featureAttributes != null) {
                        for (att in featureAttributes) {
                            //sResults += att + "=" + featureAttributes[att] + "\r\n";
                            if (att != null && att == "EACODE") {
                                sEACODE = featureAttributes[att];
                                idx = dojo.indexOf(saEACODEs, sEACODE);
                                if (idx == -1)
                                    saEACODEs.push(sEACODE);
                            }
                        }
                    }
                }
                //alert(sResults);

                // **************************************************************
                // This code allows us to test when running locally (i.e. because
                // the EACODES were removed from PRODUCTION for some reason).
                // **************************************************************
                if (serverHost == "localhost") {
                    saEACODEs.push(sUOGID); // Used to test...
                }

                if (saEACODEs == null || saEACODEs.length == 0) {
                    showWaitCursor(false);
                    alert("Sorry, there was an issue getting the EACODE's for the current grantee.  Please try again.");
                    return;
                }
                // **************************************************************
                // This code allows us to test when running locally (i.e. because
                // the EACODES were removed from PRODUCTION for some reason).
                // **************************************************************
                var query;
                if (serverHost == "localhost")
                    query = "CDBGUOGID=";  // Used to test...
                else
                    query = "EACODE=";     // This is the REAL line of code!

                sEACODE = saEACODEs[0];
                query += "'" + sEACODE + "'";
                for (var k = 1; k < saEACODEs.length; k++) {
                    sEACODE = saEACODEs[k];
                    query += " OR EACODE=";
                    query += "'" + sEACODE + "'";
                }
                var arcgisRestpoint = "/arcgis/rest/services/cpdmaps/Tract_Cpdxwalk/MapServer/1/";
                var serviceUrl = "https://" + serverHost + arcgisRestpoint;
                var outFields = "GEOID";

                // For development purposes, we can test against the egis server 
                if (serverHost == "localhost")
                    serviceUrl = "https://egis.hud.gov" + arcgisRestpoint;

                serviceUrl += "query?where=" + query;
                serviceUrl += "&outFields=" + outFields + "&returnGeometry=false&orderByFields=" + outFields + "&returnDistinctValues=true&f=pjson";
                $.getJSON(serviceUrl,
                    function (results) {
                        var newBreaks = _calculateClassBreaks(results, layer, layerConfigData);
                        _resetLayerRenderer(layer, newBreaks, layerConfigData.NumberOfBreaks, layerConfigData);
                        _finishAddingLayer(layer, layerIdx, bShow, layerConfigData, renderData);
                        showWaitCursor(false);
                    })
                .fail(
                    function (jqXHR, textStatus, err) {
                        showWaitCursor(false);
                        var error = textStatus + ", " + err;
                        alert(error);
                    });
            },
            function (err) {
                showWaitCursor(false);
                alert("Sorry, there was an issue with the task getting the EACODE's for the current grantee.  Please try again.");
            });
    }

    //New requirements on 9/15/2017
    //Look for the track IDs from the cross table that has duplicate EA codes or Grantee IDs
    function _doClassBreaksWithQuery(eaOrGranteeQuery, classBreaksParameters, layerConfigData, layer, bShow) {
        var arcgisRestpoint = "/arcgis/rest/services/cpdmaps/Tract_Cpdxwalk/MapServer/1/";
        var serviceUrl = "https://" + serverHost + arcgisRestpoint;
        var outFields = "GEOID";

        // For development purposes, we can test against the egis server 
        if (serverHost == "localhost")
            serviceUrl = "https://egis.hud.gov" + arcgisRestpoint;

        serviceUrl += "query?where=" + eaOrGranteeQuery;
        serviceUrl += "&outFields=" + outFields + "&returnGeometry=false&orderByFields=" + outFields + "&returnDistinctValues=true&f=pjson";
        $.getJSON(serviceUrl,
            function (data) {
                var features = data.features;
                if (features.length > 1) {
                    var tractList = "(";
                    features.forEach(function (feature, index) {
                        tractList += "'" + feature.attributes.GEOID + "',";
                    });
                    classBreaksParameters.query = "GEOID IN " + tractList.slice(0, -1) + ")";
                }
                else if (features.length == 1) {
                    classBreaksParameters.query = "GEOID = '" + features[0].attributes.GEOID + "'";
                }
                classBreaksParameters.f = "json";
                _doClassBreaksWithoutQuery(classBreaksParameters, layerConfigData, layer, bShow);
            })
        .fail(
            function (jqXHR, textStatus, err) {
                var error = textStatus + ", " + err;
                alert(error);
            });
    }

    function _doClassBreaksWithoutQuery(classBreaksParameters, layerConfigData, layer, bShow) {
        showWaitCursor(true);
        var iNumberOfBreaks = parseInt(layerConfigData.NumberOfBreaks);
        var gp = new Geoprocessor(soeGpServiceUrl);

        if (layerConfigData.TypeOfBreaks == "C") {
            // we do not query for custom breaks, we just use what the user entered,
            // but we still need to update the class breaks, legend, and map.
            _refreshBreaksLegendAndMap(layer, iNumberOfBreaks, layerConfigData)
            return;
        }

        showWaitCursor(true);
        _enableClassBreaksControls(false);
        var gpJobComplete = function (jobinfo) {
            var gpTask = gp.getResultData(jobinfo.jobId, 'Output');
            gpTask.then(function (result) {
                var data = result.value;
                showWaitCursor(false);
                _resetLayerRenderer(layer, data, iNumberOfBreaks, layerConfigData);
                _finishAddingLayer(layer, layerIdx, bShow, layerConfigData, renderData);
            });
        }
        var gpJobStatus = function (jobinfo) {
            var jobstatus = '';
            switch (jobinfo.jobStatus) {
                case 'esriJobSubmitted':
                    jobstatus = 'Submitted...';
                    break;
                case 'esriJobExecuting':
                    jobstatus = 'Executing...';
                    break;
                case 'esriJobSucceeded':
                    jobstatus = 'Succeeded';
                    break;
            }
            console.log("Class breaks GP Service status: " + jobstatus);
        }
        var gpJobFailed = function (err) {
            _enableClassBreaksControls(true);
            showWaitCursor(false);
            var error = textStatus + ", " + err;
            alert(sErrorGettingBreaks);
        }
        var params = setParametersForSOEGPService(classBreaksParameters);
        gp.submitJob(params, gpJobComplete, gpJobStatus, gpJobFailed);
    }

    // If the user did an "apply all" on the layerConfig widget with Regional or
    // Grantee jurisdiction symbology selected, and then they add a layer, we need
    // to query the SOE for the breaks before we add the layer to the map, since
    // we cannot store them in the database like we do for the (default) National
    // breaks.
    function _queryBreaks(layer, layerIdx, bShow, layerConfigData, renderData) {
        if (layerConfigData == null)
            return;

        var layerRenderer = layer.renderer;
        var attrField = layerRenderer.attributeField;
        var sQueryParameter = "";
        if (layerConfigData.SymbologyCode == "R") {
            _doEACodeQuery(layerConfigData, layer, attrField, layerIdx, bShow, renderData);
            return;
        }
        else if (layerConfigData.SymbologyCode == "G" || layerConfigData.SymbologyCode == "N") {
            if (search.getCurrentGranteeGraphic() == null) {
                alert(sPleaseChooseAGrantee);
                return;
            }
            if (search != null) {
                var sUOGID = search.getCurrentGranteeGraphic().attributes["UOGID"];
                var sGType = search.getCurrentGranteeType().toLowerCase();
                if (sGType == "cdbg")
                    sQueryParameter = "CDBGUOGID=";
                else if (sGType == "esg")
                    sQueryParameter = "ESGUOGID=";
                else if (sGType == "home")
                    sQueryParameter = "HOMEUOGID=";
                else if (sGType == "hopwa")
                    sQueryParameter = "HOPWAUOGID=";
                else if (sGType == "uglg") {
                    sUOGID = search.getCurrentGranteeGraphic().attributes["UGLGKEY"];
                    sQueryParameter = "UGLGKEY=";
                }
                else {
                    // is CoC - not currently supported
                    //TODO: fix this once HUD adds support for CoC Natural Breaks.
                    alert("Sorry, class breaks are not available for this type of grantee.");
                    return;
                }
                if (sUOGID == null || sUOGID.length == 0 || sUOGID.toLowerCase() == "null") {
                    alert(sErrorGettingBreaks);
                    return;
                }
                sQueryParameter += "'" + sUOGID + "'";
            }
        }
        var layerUrl = layer.url;
        var url1 = layerUrl.substring("https://".length + 1, layerUrl.length);
        var nu = url1.indexOf("/");
        var nu_url = url1.substring(nu, url1.length);
        var newLayerUrl = "https://" + serverHost + nu_url;
        // For development purposes, we can test against the production server
        // egis.hud.gov.
        if (serverHost == "localhost")
            newLayerUrl = "https://egis.hud.gov" + nu_url;
        var n = newLayerUrl.lastIndexOf("/");
        var newUrl = newLayerUrl.substring(0, n + 1)
        var layerNumber = newLayerUrl.substring(n + 1, newLayerUrl.length);

        newUrl += soeClassBreaksUrl;
        if (layerConfigData.TypeOfBreaks == "C") {
            // we do not query for custom breaks, we just use what the user entered
            return;
        }
        var classBreaksParameters = new Object();
        classBreaksParameters.layer = layerNumber;
        classBreaksParameters.type = _getBreaksNameFromCode(layerConfigData.TypeOfBreaks);
        classBreaksParameters.field = attrField;
        classBreaksParameters.breaks = layerConfigData.NumberOfBreaks;
        classBreaksParameters.negatives = layerConfigData.AllowNegatives;
        classBreaksParameters.f = "json";
        if (sQueryParameter != null && sQueryParameter.length > 0)
            _doClassBreaksWithQuery(sQueryParameter, classBreaksParameters, layerConfigData, layer, bShow);
        else {
            _doClassBreaksWithoutQuery(classBreaksParameters, layerConfigData, layer, bShow);
        }
    }

    // Note that this is different than layerConfig._resetLayerRenderer
    function _resetLayerRenderer(layer, newBreaksData, iNumberOfBreaks, layerConfigData) {
        if (newBreaksData == null || newBreaksData[0].MinValue == null) {
            //layerConfigData.TypeOfBreaks = "C";
            //_setTypeOfBreaks(layerConfigData, false);
            alert("Sorry, there was an issue getting the class breaks for " + layerConfigData.Label + ".  Please try again, or use Custom instead.");
            return;
        }
        if (layer == null)
            return;
        showWaitCursor(true);

        var breaks = layer.renderer.infos;

        // Copies the breaks we got into something ESRI can use (including labels).
        //breaks[0].minValue = newBreaksData[0].MinValue; //To avoid map "blank hole" if using the breaks of the grantee area, just use that in Natioanl level
        breaks[0].maxValue = newBreaksData[1].MinValue;
        breaks[0].label = "<" + layerConfigData.PrefixUnits + _formatNumber(newBreaksData[1].MinValue) + layerConfigData.PostfixUnits;
        breaks[1].minValue = newBreaksData[1].MinValue;
        if (breaks.length > 2) {
            breaks[1].maxValue = newBreaksData[2].MinValue;
            breaks[1].label = layerConfigData.PrefixUnits + _formatNumber(newBreaksData[1].MinValue) + "-" + layerConfigData.PrefixUnits + _formatNumber(newBreaksData[2].MinValue) + layerConfigData.PostfixUnits;
            breaks[2].minValue = newBreaksData[2].MinValue;
            if (breaks.length > 3) {
                breaks[2].maxValue = newBreaksData[3].MinValue;
                breaks[2].label = layerConfigData.PrefixUnits + _formatNumber(newBreaksData[2].MinValue) + "-" + layerConfigData.PrefixUnits + _formatNumber(newBreaksData[3].MinValue) + layerConfigData.PostfixUnits;
                breaks[3].minValue = newBreaksData[3].MinValue;
                if (breaks.length > 4) {
                    breaks[3].maxValue = newBreaksData[4].MinValue;
                    breaks[3].label = layerConfigData.PrefixUnits + _formatNumber(newBreaksData[3].MinValue) + "-" + layerConfigData.PrefixUnits + _formatNumber(newBreaksData[4].MinValue) + layerConfigData.PostfixUnits;
                    breaks[4].label = ">" + layerConfigData.PrefixUnits + _formatNumber(newBreaksData[4].MinValue) + layerConfigData.PostfixUnits;
                    breaks[4].minValue = newBreaksData[4].MinValue;
                    breaks[4].maxValue = maxBreakValue;
                }
                else {
                    breaks[3].label = ">" + layerConfigData.PrefixUnits + _formatNumber(newBreaksData[3].MinValue) + layerConfigData.PostfixUnits;
                    breaks[3].maxValue = maxBreakValue;
                }
            }
            else {
                breaks[2].label = ">" + layerConfigData.PrefixUnits + _formatNumber(newBreaksData[2].MinValue) + layerConfigData.PostfixUnits;
                breaks[2].maxValue = maxBreakValue;
            }
        }
        else {
            breaks[1].label = ">" + layerConfigData.PrefixUnits + _formatNumber(newBreaksData[1].MinValue) + layerConfigData.PostfixUnits;
            breaks[1].maxValue = maxBreakValue;
        }

        // Refresh the layer renderer and legend
        var origRenderer = layer.renderer;
        //var renderer = new esri.renderer.ClassBreaksRenderer(origRenderer.defaultSymbol, origRenderer.attributeField);
        var renderer = new esri.renderer.ClassBreaksRenderer(null, origRenderer.attributeField);
        for (var i = 0; i < iNumberOfBreaks; i++)
            renderer.addBreak(breaks[i]);
        layer.setRenderer(renderer);
        // The layer hasn't been made visible yet in this case, so no need
        // for these:
        //_doRefresh(layer);
        //legendDijit.refresh();
        showWaitCursor(false);
    }

    function _finishAddingLayer(featLayer, layerIdx, bShow, layerConfigData, renderData) {
        map.addLayer(featLayer, layerIdx);

        if (bShow) {
            var s = _getMapSvcLayerName(layerConfigData.MapSvcId);
            _initInfoTemplate(s);
        }

        // Now that we've added the featureLayer for the text layer,
        // we can create the associated LabelLayer.
        if (renderData.RendererType == "Text")
            _createLabelLayer(featLayer, renderData, layerConfigData, bShow);

        _sortLegendItems();
        legendDijit.refresh(_sortedLegendLayerInfos);
    }

    // Use this function to add your own layer to the map, and preserve the sort
    // order of the Legend (i.e. thematic layers on the bottom of the view stack).
    // You will need to create your own renderer, and infoWindow, and add it to the
    // layer before calling this function.  Note: does not add the layer to the tree.
    function _addLayer(featureLayer, layerLabel, typeOfLayer) {
        if (layerLabel == null || typeOfLayer == null)
            return;
        typeOfLayer = typeOfLayer.toLowerCase();
        var layerIdx = 0;
        if (typeOfLayer == "thematic") {
            _thematicLayers.push(layerLabel);
            // this makes thematic layers appear at the bottom of the view stack.
            layerIdx = _thematicLayers.length;
        }
        else if (typeOfLayer == "fill") {
            _fillLayers.push(layerLabel);
            // this makes fill layers appear above thematic layers in the view stack.
            layerIdx = _thematicLayers.length + _fillLayers.length;
        }
        else if (typeOfLayer == "line") {
            _outlineLayers.push(layerLabel);
            // this makes outline layers appear above thematic layers in the view stack.
            layerIdx = _thematicLayers.length + _outlineLayers.length;
        }
        else if (typeOfLayer == "outline") {
            _outlineLayers.push(layerLabel);
            // this makes outline layers appear above fill layers in the view stack.
            layerIdx = _thematicLayers.length + _fillLayers.length + _outlineLayers.length;
        }
        else if (typeOfLayer == "point") {
            _pointLayers.push(layerLabel);
            // this makes point layers appear above outline layers in the view stack.
            layerIdx = _thematicLayers.length + _fillLayers.length + _outlineLayers.length + _pointLayers.length;
        }
        else if (typeOfLayer == "text") {
            _textLayers.push(layerLabel);
            // this makes text layers appear above point layers in the view stack.
            layerIdx = _thematicLayers.length + _fillLayers.length + _outlineLayers.length + _pointLayers.length + _textLayers.length;
        }

        legendLayerInfos.push({ layer: featureLayer, title: layerLabel });

        var tempHook = dojo.connect(featureLayer, "onUpdateEnd", function () {
            showWaitCursor(false);
            // make sure grantee polygon is on top
            if (search != null)
                search.reorderGranteePolygonLayer(_thematicLayers.length + _fillLayers.length + _outlineLayers.length);
            // Disconnect so this doesn't run again in the next onUpdateEnd
            dojo.disconnect(tempHook);
            tempHook = null;
        });
        var tempHook2 = dojo.connect(featureLayer, "onUpdateStart", function () {
            showWaitCursor(true);
            dojo.disconnect(tempHook2);
            tempHook2 = null;
        });

        map.addLayer(featureLayer, layerIdx);

        _sortLegendItems();
        legendDijit.refresh(_sortedLegendLayerInfos);
        //showWaitCursor(true);
    }

    // Will sort legendLayerInfos by type and then name within types, then
    // reload them with thematic on the bottom, then fill, outline, then point,
    // then text - results will be stored in _sortedLegendLayerInfos.
    function _sortLegendItems() {
        _thematicLayers.sort();
        _fillLayers.sort();
        _outlineLayers.sort();
        _pointLayers.sort();
        _textLayers.sort();

        var sortedLayers = [];
        // part of fix for 494 (reversed order to match FLEX app)
        // note that order here is important (i.e. be sure to call these in the
        // order you want them to appear in the legend).
        sortedLayers.push.apply(sortedLayers, _thematicLayers);
        sortedLayers.push.apply(sortedLayers, _fillLayers);
        sortedLayers.push.apply(sortedLayers, _outlineLayers);
        sortedLayers.push.apply(sortedLayers, _pointLayers);
        sortedLayers.push.apply(sortedLayers, _textLayers);

        _sortedLegendLayerInfos = [];
        var iNumLayers = sortedLayers.length;
        var sortedElement = null;
        var bFound = false;
        var j = 0;
        for (var i = sortedLayers.length - 1; i >= 0; i--) {
            sortedElement = sortedLayers[i];
            bFound = false;
            j = 0;
            while (!bFound && j < legendLayerInfos.length) {
                if (sortedElement == legendLayerInfos[j].title) {
                    bFound = true;
                    _sortedLegendLayerInfos.push(legendLayerInfos[j]);
                }
                j++;
            }
        }
        // fix for 488
        var layer = null;
        var k = _sortedLegendLayerInfos.length - 1;
        // part of fix for 494 (reversed order to match FLEX app)
        var t = 0;
        while (k >= 0) {
            // part of fix for 494 (reversed order to match FLEX app)
            //layer = map.getLayer(_sortedLegendLayerInfos[k].layer.id);
            layer = map.getLayer(_sortedLegendLayerInfos[t++].layer.id);
            map.reorderLayer(layer, k + 1);
            k--;
        }
    }

    // Holds ALL the rows from the cpdmaps_canned_maps table.  Will be used to
    // build the canned maps list.
    var _cannedMaps = null;

    // Loads _cannedMaps from the database
    function _getCannedMaps() {
        var sUrl = "https://" + serverHost + "/CpdWebServicesJs/Config/DataService/cannedMaps";
        showWaitCursor(true);
        $.getJSON(sUrl,
            function (data) {
                _cannedMaps = data;
                //alert('got _cannedMaps: ' + _cannedMaps.length);
                if (data != null)
                    _addCannedMaps();
                showWaitCursor(false);
            })
        .fail(
            function (jqXHR, textStatus, err) {
                showWaitCursor(false);
                var error = textStatus + ", " + err;
                alert("Sorry, there was an error while getting the canned maps.  Please restart the application.");
            });
    }

    // Adds the canned maps to the idCannedMapsSelect drop list.
    function _addCannedMaps() {
        if (_cannedMaps == null || _cannedMaps.length==0)
            return;
        var sel = $("#idCannedMapsSelect");
        var opt0 = "<option value='none'>" + "Custom" + "</option>";
        sel.append(opt0);
        for (var i = 0; i < _cannedMaps.length; i++) {
            var opt = "<option value='" + _cannedMaps[i].CMapId + "'>" + _cannedMaps[i].Label + "</option>";
            sel.append(opt);
        }

        sel.change(function () {
            // CAUTION!  Be sure to call _uncheckAllLayers and not uncheckAllLayers here
            // or you will reset this.value since THAT version (in main.js) resets
            // everything.
            _uncheckAllLayers();

            if ($('#idCannedMapsSelect').val() == "none")
                return;

            var sUrl = "https://" + serverHost + "/CpdWebServicesJs/Config/DataService/cannedMapConfig/" + $('#idCannedMapsSelect').val();
            showWaitCursor(true);
            $.getJSON(sUrl,
                function (data) {
                    //alert('got data: ' + data.length);
                    if (data != null) {
                        var nodeId = null;
                        var node = null;
                        // turn on each layer in the tree
                        for (i = 0; i < data.length; i++) {
                            nodeId = "#" + data[i];
                            node = $(nodeId);
                            _check(node);
                        }
                    }
                    showWaitCursor(false);
                })
            .fail(
                function (jqXHR, textStatus, err) {
                    showWaitCursor(false);
                    var error = textStatus + ", " + err;
                    alert("Sorry, there was an error while getting the layers for the canned map.  Please try again.");
                    // auto-select the first one (defaults to "none")
                    $('#idCannedMapsSelect').prop("selectedIndex", 0);
                });
        });

        // auto-select the first one (defaults to "none")
        $('#idCannedMapsSelect').prop("selectedIndex", 0);
    }

    // Holds ALL the rows from the cpdmaps_map_service_layers table.  Will be
    // used to build the URL's for the web/map/identify services we use.  Note:
    // each map_service_layer row can correspond to one or more "layers" in the
    // layerTree, and zero or more layerId's for identifyTasks!
    var _mapSvcLayers = null;

    // Loads _mapSvcLayers
    function _getMapSvcLayers() {
        var sUrl = "https://" + serverHost + "/CpdWebServicesJs/Config/DataService/mapServiceLayers";
        $.getJSON(sUrl,
            function (data) {
                _mapSvcLayers = data;
                //alert('got _mapSvcLayers: ' + _mapSvcLayers.length);
                _initIdentSvcsContent();
            })
        .fail(
            function (jqXHR, textStatus, err) {
                var error = textStatus + ", " + err;
                alert("_getMapSvcLayers: Request Failed: " + error);
            });
    }

    // Returns the URL for the row in the cpdmaps_map_service_layers table for
    // the MapSvcId passed in.  Pass true for bIncludeLayerNumber if you want
    // /LAYER_NUMBER appended to the end.
    function _getMapSvcLayerURL(sMapSvcId, bIncludeLayerNumber) {
        var sURL = null;
        var msl = _getMapSvcLayer(sMapSvcId);
        if (msl != null) {
            sURL = "https://" + msl.MapSvcServer + "/ArcGIS/rest/services/" + msl.MapSvcFolder + "/" + msl.MapSvcName
                       + "/MapServer";
            if (bIncludeLayerNumber)
                sURL += "/" + msl.LayerNumber;
        }
        return sURL;
    }

    // Returns the LAYER_NUMBER for the row in the cpdmaps_map_service_layers
    // table which corresponds with the MAP_SVC_ID passed in.
    function _getMapSvcLayerNumber(sMapSvcId) {
        var msl = _getMapSvcLayer(sMapSvcId);
        if (msl != null)
            return msl.LayerNumber;
        return null;
    }

    // Returns the LAYER_NAME (i.e. actual layer name published by the map service)
    // for the row in the cpdmaps_map_service_layers table which corresponds with
    // the MAP_SVC_ID passed in.
    function _getMapSvcLayerName(sMapSvcId) {
        var msl = _getMapSvcLayer(sMapSvcId);
        if (msl != null)
            return msl.LayerName;
        return null;
    }

    // Returns the row in the cpdmaps_map_service_layers table for the
    // MAP_SVC_ID passed in.
    function _getMapSvcLayer(sMapSvcId) {
        if (sMapSvcId == null || sMapSvcId.length == 0 || _mapSvcLayers == null || _mapSvcLayers.length == 0)
            return null;
        // grab the record from the MapServiceLayer table we already loaded at startup.
        var i = 0;
        var mslayer = null;
        while (i < _mapSvcLayers.length && mslayer == null) {
            if (_mapSvcLayers[i].MapSvcId == sMapSvcId)
                mslayer = _mapSvcLayers[i];
            i++;
        }
        return mslayer;
    }

    // part of 544
    // Returns the row in the cpdmaps_map_service_layers table for the
    // info passed in.
    function _getMapSvcLayerByServerAndLayerNumber(sMapSvcServer,sMapSvcFolder,sMapSvcName,sLayerNumber) {
        if (sMapSvcServer == null || sMapSvcServer.length == 0 || sMapSvcFolder == null ||
            sMapSvcFolder.length == 0 || sMapSvcName == null || sMapSvcName.length == 0 ||
            sLayerNumber == null || sLayerNumber.length == 0) {
            return null;
        }
        var i = 0;
        var mslayer = null;
        while (i < _mapSvcLayers.length && mslayer == null) {
            if (_mapSvcLayers[i].MapSvcServer == sMapSvcServer &&
                _mapSvcLayers[i].MapSvcFolder == sMapSvcFolder &&
                _mapSvcLayers[i].MapSvcName == sMapSvcName &&
                _mapSvcLayers[i].LayerNumber == sLayerNumber) {
                mslayer = _mapSvcLayers[i];
            }
            i++;
        }
        return mslayer;
    }

    // Returns the row in the cpdmaps_map_service_layers table for the
    // (actual) LAYER_NAME passed in.
    function _getMapSvcLayerByLayerName(sLayerName) {
        if (sLayerName == null || sLayerName.length == 0 || _mapSvcLayers == null || _mapSvcLayers.length == 0)
            return null;
        // grab the record from the MapServiceLayer table we already loaded at startup.
        var i = 0;
        var mslayer = null;
        while (i < _mapSvcLayers.length && mslayer == null) {
            if (_mapSvcLayers[i].LayerName == sLayerName)
                mslayer = _mapSvcLayers[i];
            i++;
        }
        return mslayer;
    }

    // Returns an array of integers containing the set of LAYER_NUMBER's found in
    // the cpdmaps_map_service_layers table for the items passed in.
    function _getLayerIdsForMapSvcLayer(sMapSvcServer,sMapSvcFolder,sMapSvcName) {
        if (sMapSvcServer == null || sMapSvcServer.length == 0 || sMapSvcFolder == null ||
            sMapSvcFolder.length == 0 || sMapSvcName == null || sMapSvcName.length == 0) {
            return null;
        }
        var i = 0;
        var bFound = false;
        var layerIds = [];
        while (i < _mapSvcLayers.length) {
            if (_mapSvcLayers[i].MapSvcServer == sMapSvcServer &&
                _mapSvcLayers[i].MapSvcFolder == sMapSvcFolder &&
                _mapSvcLayers[i].MapSvcName == sMapSvcName) {
                var j = 0;
                bFound = false;
                while (!bFound && j < layerIds.length) {
                    if (layerIds[j] == _mapSvcLayers[i].LayerNumber) {
                        bFound = true;
                    }
                    j++;
                }
                if (!bFound)
                    layerIds.push(_mapSvcLayers[i].LayerNumber);
            }
            i++;
        }
        return layerIds;
    }

    // A map of unique LAYER_NAME's from the map_service_layers table to
    // objects which hold the information needed for the InfoWindow.  Each
    // object (indexed by LAYER_NAME) contains the MAP_SVC_ID, the title to
    // show for the InfoWindow tab for the data, and a Content HTML string
    // to display for the "layer" in the InfoWindow (based on the Fields,
    // Labels, Format_Type, and OrderNum associated with it. See the
    // _initInfoTemplate function for the creation of the .Content stuff.
    // e.g. _identSvcsContent["Voucher Concentration"] = {
    //                                           MapSvcId:"Voucher_Concentration",
    //                                           InfoWinTitle:"Voucher_Concentration",
    //                                           Content:"Number of Vouchers:${HCV_PUBLIC}<br/>Vouchers as a % of Total Housing Units:${HCV_PCT_RENTER_OCC_UNITS}" }
    var _identSvcsContent = {};

    // Loads _identSvcsContent
    function _initIdentSvcsContent() {
        var sUrl = "https://" + serverHost + "/CpdWebServicesJs/Config/DataService/identifyMappings";
        $.getJSON(sUrl,
            function (data) {
                var i = 0;
                while (i < data.length) {
                    var e = { MapSvcId: data[i].MapSvcId, InfoWinTitle: data[i].InfoWinTitle };  // note: content will be set later.
                    var s = _getMapSvcLayerName(data[i].MapSvcId);
                    // There are 4 layers which have an associated County and State layer that
                    // we are doing some behind the scenes switching on, and we don't want to
                    // overwrite them: CHAS, Demographic, Housing, and Socioeconomic.
                    if (_identSvcsContent[s] == null) {
                        _identSvcsContent[s] = e;
                        // Note: for performance reasons, we'll only kick off the init
                        // of the info template when the user turns on the layer the
                        // first time (i.e. see _showLayer).
                        //_initInfoTemplate(s);
                    }
                    i++;
                }
                _getIdentSvcLayers();
            })
        .fail(
            function (jqXHR, textStatus, err) {
                var error = textStatus + ", " + err;
                alert("_initIdentSvcsContent: Request Failed: " + error);
            });
    }

    // Array of MapServiceLayer objects which holds the unique set of MAP_SVC_SERVER,
    // MAP_SVC_FOLDER, MAP_SVC_NAME rows from the map_service_layers table which have
    // an entry in the identy_layer table (i.e. does not include the LAYER_NUMBER).
    // Will be used to build the URL's for the IdentifyTasks we need for the InfoWindow.
    var _identSvcLayers = null;

    // Loads _identSvcLayers
    function _getIdentSvcLayers() {
        var sUrl = "https://" + serverHost + "/CpdWebServicesJs/Config/DataService/identifyServiceLayers";
        $.getJSON(sUrl,
            function (data) {
                _identSvcLayers = data;
                //alert('got _identSvcLayers: ' + _identSvcLayers.length);
                _getIdentSvcLayerURLs();
            })
        .fail(
            function (jqXHR, textStatus, err) {
                var error = textStatus + ", " + err;
                alert("_getIdentSvcLayers: Request Failed: " + error);
            });
    }

    // Holds the base URL's (i.e. without the LAYER_NUMBER) for the unique rows from the
    // cpdmaps_map_service_layers table (based on unique combinations of MAP_SVC_SERVER,
    // MAP_SVC_FOLDER, and MAP_SVC_NAME) which have an entry in the cpdmaps_identy_layer
    // table.  Will be used to build the IdentifyTasks we need to do the InfoWindow.
    var _identSvcLayerURLs = null;

    // Loads _identSvcLayerURLs
    function _getIdentSvcLayerURLs() {
        var sUrl = "https://" + serverHost + "/CpdWebServicesJs/Config/DataService/identifyServiceURLs";
        $.getJSON(sUrl,
            function (data) {
                _identSvcLayerURLs = data;
                //alert('got _identSvcLayerURLs: ' + _identSvcLayerURLs.length);
                _initIdentSvcLayerIds();
            })
        .fail(
            function (jqXHR, textStatus, err) {
                var error = textStatus + ", " + err;
                alert("_getIdentSvcLayerURLs: Request Failed: " + error);
            });
    }

    // An array of arrays of integers to hold the layerId's from the rows in the
    // cpdmaps_map_service_layers table which have at least one reference to them
    // in the cpdmaps_identify_layers table.  Each element in the outer array
    // corresponds to one of the unique base URL's in _identSvcLayerURLs.
    var _identSvcLayerIds = null;

    // Loads _identSvcLayerIds.
    function _initIdentSvcLayerIds() {
        _identSvcLayerIds = [];
        if (_identSvcLayers == null || _identSvcLayers.length == 0) {
            return;
        }

        var i = 0;
        // For each identify service, figure out the unique layerId's
        while (i < _identSvcLayers.length) {
            var lIds = _getLayerIdsForMapSvcLayer(_identSvcLayers[i].MapSvcServer, _identSvcLayers[i].MapSvcFolder, _identSvcLayers[i].MapSvcName);
            _identSvcLayerIds.push(lIds);
            i++;
        }

        _initIdentifyTasks();
    }

    // Objects which are essentially an associative array (which we don't use
    // because associative arrays are bad) are a little weird in that they do
    // not have a .length or .size function defined, so we define one here.
    // _identSvcsContent is an Object which is essentially an associative array.
    Object.size = function (obj) {
        var size = 0, key;
        for (key in obj) {
            if (obj.hasOwnProperty(key)) size++;
        }
        return size;
    };

    // Returns true if the mapSvcLayer passed in has at least one entry in the
    // cpdmaps_identify_layers table
    function _isIdentSvcLayer(mapSvcLayer) {
        if (mapSvcLayer == null || _identSvcsContent == null || _identSvcsContent.length == 0)
            return false;
        var i = 0;
        // Objects which are essentially an associative array (which we don't
        // use because associative arrays are bad) are a little weird in how
        // we loop through them - hence this odd code here.
        for (var propt in _identSvcsContent) {
            //alert(propt + ': ' + _identSvcsContent[propt]);
            if (_identSvcsContent[propt].MapSvcId == mapSvcLayer.MapSvcId)
                return true;
        }
        return false;
    }

    // set this to false if you want to make the Identify stuff hit all layers
    // regardless of being visible or not.  Default is true.
    var _bIdentifyOnlyVisibleLayers = true;

    // Loads _identifyTasks with the subset of unique records from the map_service_layer
    // table (i.e. MINUS THE LAYER_NUMBER) which have at least one entry in the
    // identify_config table for the "layers" in the layerTree.  Also loads
    // _identifyParams with corresponding IdentifyParameters objects with the layerId's
    // for those records.
    function _initIdentifyTasks() {
        _identifyTasks = [];
        _identifyParams = [];

        if (_deferredIdentifyResults != null) {
            delete _deferredIdentifyResults;
        }

        if (_identSvcLayerURLs != null && _identSvcLayerURLs.length > 0) {
            var i = 0;

            // Now create the identifyTasks...
            while (i < _identSvcLayerURLs.length) {
                var identifyTask = new esri.tasks.IdentifyTask(_identSvcLayerURLs[i]);
                _identifyTasks.push(identifyTask);
                var identifyParams = new esri.tasks.IdentifyParameters();
                identifyParams.tolerance = 3;
                identifyParams.returnGeometry = true;
                if (_bIdentifyOnlyVisibleLayers) {
                    // Since _initIdentifyTasks() is only called once at startup,
                    // we'll assume there are no visible layers yet, and will let the
                    // _showLayer function update the layerIds as needed (note that
                    // "layerId" here is LAYER_NUMBER in CPDMAPS_MAP_SERVICE_LAYER
                    // while "layerID" in _showLayer is LAYER_ID in the
                    // CPDMAPS_LAYERS_CONFIG table!).
                    identifyParams.layerIds = [];
                }
                else {
                    // Here we are assuming we want the IdentifyTask to search on all
                    // layers all the time whether they are visible or not.
                    identifyParams.layerIds = _identSvcLayerIds[i];
                }
                // Note that LAYER_OPTION_VISIBLE means "only those whose geometry is within
                // the current map extent", and that you still need to only pass whichever
                // layersIds you want to hit via the code above.  Passing LAYER_OPTION_ALL
                // is a very bad idea if you have a lot of layers.
                identifyParams.layerOption = esri.tasks.IdentifyParameters.LAYER_OPTION_VISIBLE;
                identifyParams.width = map.width;
                identifyParams.height = map.height;
                _identifyParams.push(identifyParams);
                i++;
            }
        }
        showWaitCursor(false);
    }

    // Layers which are subject to the "All Grantees" vs. "State Grantees" vs.
    // "Entitlement Grantees" data layers are not like the others.  This function
    // will find the appropriate _identifyParams object, and remove the old
    // LAYER_NUMBER associated with the layerConfigLayerId passed in, then will
    // add the newLayerNumber to the identifyParams for that layer, so the
    // identify task will look in the right place.
    function _updateDataLayerInIdentifyTask(layerConfigLayerId, newLayerNumber) {
        if (_treeLayerIdToMapSvcId == null || _treeLayerIdToMapSvcId[layerConfigLayerId] == null)
            return;
        var sMapSvcId = _treeLayerIdToMapSvcId[layerConfigLayerId];
        var mapSvcItem = _getMapSvcLayer(sMapSvcId);
        var oldLayerIds = null;
        var iIdx = _getIdentifyTaskIdx(mapSvcItem);
        if (iIdx != -1) {
            oldLayerIds = _identifyParams[iIdx].layerIds;
            _identifyParams[iIdx].layerIds = [];
            _identifyParams[iIdx].layerIds.push(newLayerNumber);
        }
    }

    // Will find the appropriate _identifyParams object, and include or remove the
    // LAYER_NUMBER associated with the layerConfigLayerId passed in.  There are 4
    // special (actual) map layers where the user can choose between Tract (default),
    // County, and State: CHAS, Demographic, Housing, and Socioeconomic.  If you
    // pass true for bUseCounty or bUseState, this function will operate on the
    // appropriate version of said layer.
    function _useLayerIdInIdentifyTasks(layerConfigLayerId, bInclude, bUseCounty, bUseState) {
        // The very first time a layer is made visible, _treeLayerIdToMapSvcId is
        // not guaranteed to be set due to the asynchronous nature of the application,
        // so we can go ahead and return if that is the case, and a subsequent follow
        // up call to this function will catch things.
        if (_treeLayerIdToMapSvcId == null || _treeLayerIdToMapSvcId[layerConfigLayerId] == null)
            return;
        var sMapSvcId = _treeLayerIdToMapSvcId[layerConfigLayerId];
        var baseMapSvcItem = _getMapSvcLayer(sMapSvcId);
        var countyMapSvcItem = _getMapSvcLayer(sMapSvcId + "County");
        var stateMapSvcItem = _getMapSvcLayer(sMapSvcId + "State");
        if (bUseCounty)
            sMapSvcId += "County";
        else if (bUseState)
            sMapSvcId += "State";
        var mapSvcItem = _getMapSvcLayer(sMapSvcId);
        // Since _identSvcLayers was used to build _identifyParams in a one-to-one
        // fashion, we can get the index of the _identifyParams whose layerId's we
        // need to update from the one entry in _identSvcLayers whose MAP_SVC_SERVER,
        // MAP_SVC_FOLDER, and MAP_SVC_NAME match the one we got for the "layer" in
        // the tree.
        var iIdx = _getIdentifyTaskIdx(mapSvcItem);
        if (iIdx == -1)
            return;
        // copy any existing layerId's OTHER THAN the one for the item in question,
        // (or its county or state variants) back into the _identifyParams in question.
        var oldLayerIds = _identifyParams[iIdx].layerIds;
        _identifyParams[iIdx].layerIds = [];
        var j = 0;
        if (oldLayerIds != null) {
            while (j < oldLayerIds.length) {
                if ((countyMapSvcItem == null || oldLayerIds[j] != countyMapSvcItem.LayerNumber) &&
                    (stateMapSvcItem == null || oldLayerIds[j] != stateMapSvcItem.LayerNumber) &&
                    oldLayerIds[j] != baseMapSvcItem.LayerNumber) {
                    _identifyParams[iIdx].layerIds.push(oldLayerIds[j]);
                }
                j++;
            }
        }
        // now add the one in question back in if needed.
        if (bInclude && mapSvcItem != null)
            _identifyParams[iIdx].layerIds.push(mapSvcItem.LayerNumber);
    }

    // Returns the index of the item in _identSvcLayers which corresponds to the
    // item from CPDMAPS_MAP_SERVICE_LAYER that is passed in via mapSvcItem.
    function _getIdentifyTaskIdx(mapSvcItem) {
        if (mapSvcItem == null || _identSvcLayers == null || _identSvcLayers.length==0)
            return -1;

        var i = 0;
        while (i < _identSvcLayers.length) {
            if (_identSvcLayers[i].MapSvcServer == mapSvcItem.MapSvcServer &&
                _identSvcLayers[i].MapSvcFolder == mapSvcItem.MapSvcFolder &&
                _identSvcLayers[i].MapSvcName == mapSvcItem.MapSvcName) {
                return i;
            }
            i++;
        }

        return -1;
    }

    // Will find any IdentifyTasks associated with each visible "layer" in the layerTree,
    // and set the list of layerId's to search on in it's associated IdentifyParam.  Also
    // resets all the stuff used during the Identify execution.
    function _prepIdentifyParams() {
        if (_deferredIdentifyResults != null) {
            delete _deferredIdentifyResults;
        }
        _deferredIdentifyResults = new Array();
        _iIdentifyTaskPendingCount = 0;
        _iIdentifyTaskCompletedCount = 0;

        // Note: see _showLayer() for the turning on/off of layerId's we are to
        // include in the IdentifyTask search.

        // Note: this COULD be changed to add one for each visible layer we are
        // including in the search, but that has the effect of not showing the
        // user anything until all the tasks have completed, and that gives the
        // usability illusion of it taking a long time to complete.
        _iIdentifyTaskPendingCount += 1;
    }

    // Will be loaded with IdentifyTask objects - one for each of the subset of records
    // from the map_service_layer table which have at least one entry in the identify_config
    // table.
    var _identifyTasks = [];
    // Will be loaded with IdentifyParam objects - one for each IdentifyTask in _identifyTasks
    // so we can tell the IdentifyTask which LAYER_NUMBER's to examine, etc.
    var _identifyParams = [];
    // Array of arrays to hold the results of the IdentifyTasks (which arrive in an asynchronous
    // fashion from the IdentifyTasks in _identifyTasks).
    var _deferredIdentifyResults = new Array();
    // These are used to show the InfoWindow only after at least one of the IdentifyTasks
    // in _identifyTasks has completed.
    var _iIdentifyTaskPendingCount = 0;
    var _iIdentifyTaskCompletedCount = 0;

    // Returns a string with the HTML content to be shown for the "layer" in the
    // InfoWindow using the FIELD's and LABEL's associated with the identify layer
    // name passed in.
    function _initInfoTemplate(sIdentifyLayerName) {
        if (sIdentifyLayerName==null || sIdentifyLayerName.length==0)
            return;
        if (_identSvcsContent == null || Object.size(_identSvcsContent) == 0)
            return;
        if (_identSvcsContent[sIdentifyLayerName] == null)
            return;
        // If we've already initialized the info template for the layer, get out.
        if (_identSvcsContent[sIdentifyLayerName].Content != null)
            return;

        var sContent = "";
        // kick off a lookup of the Fields and Labels for the "layer", and build
        // HTML from the FIELD's, LABEL's, FORMAT_TYPE's, and ORDERNUM for the
        // data fields for the "layer" that we get back.
        var sUrl = "https://" + serverHost + "/CpdWebServicesJs/Config/DataService/identifyServiceFields/" + _identSvcsContent[sIdentifyLayerName].MapSvcId;
        $.getJSON(sUrl,
            function (data) {
                //alert('got Fields and Labels');
                f = data.Fields;
                l = data.Labels;
                t = data.FormatTypes;
                o = data.OrderNums;
                if (f != null && f.length > 0 && l != null && f.length == l.length &&
                    t != null && t.length > 0 && o != null && o.length > 0 &&
                    t.length == f.length && o.length == f.length) {
                    // If you want to just do a raw dump of the fields/values do this:
                    //sContent = "${*}";
                    var i = 0;
                    sContent = "<table>";
                   
                    //var sTDa = "<tr valign='top'><td style='min-width:215px;width:215px;'>";
                    //var sTDb = ":</td><td style='min-width:140px;width:140px;text-align:right'>$";

                    var sTDa, sTDab, sTDb;
                    //For HEROS
                    if (f[0] == 'PROJECT_NAME') {
                        sTDab = "<td style='min-width:150px;width:150px;'>";
                        sTDb = ":</td><td style='min-width:205px;width:205px;text-align:left'>$";
                    }
                    else {
                        sTDab = "<td style='min-width:215px;width:215px;'>";
                        sTDb = ":</td><td style='min-width:140px;width:140px;text-align:right'>$";
                    }
                    while (i < f.length) {
                        // TODO: prevent empty rows
                        // TODO: show value in Label column if Label is null
                        // *************************************************************************
                        // CAUTION! If you define your own custom formatting functions like we have
                        // here, they MUST be placed in main.js (i.e. made global), and not within
                        // THIS class.  Otherwise, they will never be called, but will not throw any
                        // errors either so you will have no idea why they don't work.  ESRI fails to
                        // mention this in their documentation.
                        // *************************************************************************
                        sTDa = "<tr valign='top' style='" + getbgcolor(i) + "'>" + sTDab;
                        if (t[i] == "integer")
                            sContent += sTDa + l[i] + sTDb + "{" + f[i] + ":integerFormat}</td></tr>";
                        else if (t[i] == "percent")
                            sContent += sTDa + l[i] + sTDb + "{" + f[i] + ":percentFormat}</td></tr>";
                        else if (t[i] == "money")
                            sContent += sTDa + l[i] + sTDb + "{" + f[i] + ":moneyFormat}</td></tr>";
                        else if (t[i] == "float")
                            sContent += sTDa + l[i] + sTDb + "{" + f[i] + ":floatFormat}</td></tr>";
                        else if (t[i] == "footnote")
                            sContent += "<tr><td colspan=\"2\"><i>" + l[i] + "</i></td></tr>";
                        else
                            sContent += sTDa + l[i] + sTDb + "{" + f[i] + ":noNullsFormat}</td></tr>";
                        i++;
                    }
                    sContent += "</table>";
                    _identSvcsContent[sIdentifyLayerName].Content = sContent;
                }
            })
        .fail(
            function (jqXHR, textStatus, err) {
                var error = textStatus + ", " + err;
                alert("get Fields/Labels: Request Failed: " + error);
            });
    }

    function getbgcolor(trcount) {

        var grey = "background-color: #E6E6E6;";
        var white = "background-color: #FFFFFF;";
        var odd = trcount % 2;
        if (odd == 1) { return white; }
        else { return grey; }
    }


    // Kicks off the identifyTasks associated with the visible "layers" in the layerTree.
    // Also see _initIdentifyWrapUp().
    function _doIdentifyTask(evt) {
        if (_identifyTasks == null || _identifyTasks.length == 0)
            return;
        _prepIdentifyParams();
        // kick off the lookup for each identifyTask/identifyParams we have
        var i = 0;
        var iNumStarted = 0;
        while (i < _identifyTasks.length) {
            // this prevents search on those Identify URL's which have no visible layers
            if (_identifyParams[i].layerIds == null || _identifyParams[i].layerIds.length == 0) {
                i++;
                continue;
            }
            _identifyParams[i].geometry = evt.mapPoint;
            _identifyParams[i].mapExtent = map.extent;
            // part of fix for 544
            var n = 0;
            var layerDefs = [];
            while (n < _identifyParams[i].layerIds.length) {
                var lId = parseInt(_identifyParams[i].layerIds[n]);
                var msl = _getMapSvcLayerByServerAndLayerNumber(_identSvcLayers[i].MapSvcServer,
                            _identSvcLayers[i].MapSvcFolder, _identSvcLayers[i].MapSvcName,
                            _identifyParams[i].layerIds[n].toString());
                if (msl != null) {
                    var layerConfigData = _getVisibleLayerConfig2(msl.MapSvcId);
                    if (layerConfigData != null && layerConfigData.ConfigType == "TDY") {
                        if (layerConfigData.LayerDefExp != null)
                            layerDefs[lId] = layerConfigData.LayerDefExp;
                        else
                            layerDefs[lId] = "";
                    }
                }
                n++;
            }
            _identifyParams[i].layerDefinitions = layerDefs;
            deferredIdentifyResults = _identifyTasks[i].execute(_identifyParams[i]);
            showWaitCursor(true);
            _deferredIdentifyResults.push(deferredIdentifyResults);
            deferredIdentifyResults.addCallback(function (response) {
                if (response == null || response.length == 0) {
                    _iIdentifyTaskCompletedCount++;
                    if (_iIdentifyTaskCompletedCount == _iIdentifyTaskPendingCount)
                        _initIdentifyWrapUp();
                    return null;
                }
                else {
                    // Note that code right here gets executed once for each IdentifyTask
                    return dojo.map(response, function (result) {
                        // Note that the code here gets executed once for each layerId
                        // for the IdentifyTask.
                        _iIdentifyTaskCompletedCount++;
                        if (_iIdentifyTaskCompletedCount == _iIdentifyTaskPendingCount)
                            _initIdentifyWrapUp();

                        if (result == null)
                            return null;

                        var sLayerName = result.layerName;

                        // Deal with special cases here.
                        sLayerName = sLayerName.replace(" - Entitlement Grantee", "");
                        sLayerName = sLayerName.replace(" - State Grantee", "");

                        if (_identSvcsContent[sLayerName] == null)
                            alert("Sorry, the Identify Configuration is missing for this layer: " + sLayerName);

                        var feature = result.feature;
                        feature.attributes.layerName = sLayerName;
                        // Note: you MUST include "esri." in the call to new or else
                        // the call to new will explode.
                        var infoTemplate = new esri.InfoTemplate("${NAME}", (_identSvcsContent[sLayerName]!=null) ? _identSvcsContent[sLayerName].Content : "${*}");
                        // Set title to the INFO_WIN_TITLE we have in the database.
                        infoTemplate.setTitle((_identSvcsContent[sLayerName] != null) ? _identSvcsContent[sLayerName].InfoWinTitle : sLayerName);
                        feature.setInfoTemplate(infoTemplate);
                        return feature;
                    });
                }
            });
            i++;
            iNumStarted++;
        }

        if (iNumStarted == 0)
            showWaitCursor(false);

        // Note that InfoWindow expects an array of features from each deferred object
        // that you pass. If the response from the task execution above is not an array
        // of features, then you need to add a callback like the one above to
        // post-process the response and return an array of features.

        // set the point they clicked on so we can show the InfoWindow at the right
        // location later.
        _mapPoint = evt.mapPoint;
    }

    // Used to wrap up the Identify stuff once one of the IdentifyTasks completes.
    var _identifyTimer = null;
    var _mapPoint = null;

    // Starts a timer which will cause the wrap up of the Identify stuff.
    function _initIdentifyWrapUp() {
        _identifyTimer = setTimeout(function () {
            _onIdentifyTimer()
        }, 1000);
    }

    // Responds to the _identifyTimer timer, and wraps up of the Identify stuff.
    function _onIdentifyTimer() {
        clearTimeout(_identifyTimer);
        if (_deferredIdentifyResults == null || _deferredIdentifyResults.length == 0) {
            showWaitCursor(false);
            return;
        }
        allDeferredIdentifyResults = [];
        i = 0;
        while (i < _deferredIdentifyResults.length) {
            allDeferredIdentifyResults.push(_deferredIdentifyResults[i]);
            i++;
        }
        map.infoWindow.setFeatures(allDeferredIdentifyResults);
        map.infoWindow.show(_mapPoint);
        showWaitCursor(false);
    }

    function _createFeatLayer(layerConfigData, bShow) {
        // Note: by default, ESRI will only show the infoWindow for the topmost
        // layer if you assign an infoTemplate to the FeatureLayer here, but we
        // want to display a (multi-tabbed) infoWindow for ALL visible layers via
        // the new esri.dijit.Popup we define in main.js instead, so these are
        // commented out (along with the assignment below).  See the doIdentifyTask
        // related stuff instead.
        //var infoTemplate = new InfoTemplate("${NAME}", "${*}");
        //infoTemplate.setTitle("Information");

        var sMapSvcId = layerConfigData.MapSvcId;
        if (layerConfigData.ConfigType == "TSC") {
            if (_applyToAllThematicSource == "C")
                sMapSvcId += "County";
            else if (_applyToAllThematicSource == "S")
                sMapSvcId += "State";
        }

        var layerUrl = _getMapSvcLayerURL(sMapSvcId, true);
        var featLayer = new esri.layers.FeatureLayer(layerUrl, {
            id: layerConfigData.LayerId,
            mode: FeatureLayer.MODE_ONDEMAND,
            opacity: layerConfigData.LayerAlpha,
            outFields: [_getOutFields(layerConfigData)],
            // See big note above to see why this next line is commented out.
            //infoTemplate: infoTemplate,
            visible: bShow,
            maxAllowableOffset: calcOffset()
        });

        return featLayer;
    }

    function calcOffset() {
        return (map.extent.getWidth() / map.width);
    }

    // Will return a string with comma separated field names (one for each column
    // we want to include in the data returned for the "layer").  Determined by
    // the rows in the identify_config table for the mapSvcId associated with
    // the item from the layers_config table passed in.
    function _getOutFields(layerConfigData) {
        var sOutFields = "*";
        // TODO: only return the outfields we care about for the "layer"?
        return sOutFields;
    }

    /// <summary>Creates new class break renderer.</summary>
    /// <param name="rendConfig" type="Json Object">Renderer Json object .</param>
    /// <returns type="esri.renderer.ClassBreaksRenderer">ClassBreaks Renderer.</returns>
    function _createClassBreaksRenderer(rendConfig) {
        var symbol = new esri.symbol.SimpleFillSymbol();
        symbol.setColor(new dojo.Color([150, 150, 150, 0.5]));
        //var renderer = new esri.renderer.ClassBreaksRenderer(symbol, rendConfig.Field);
        var renderer = new esri.renderer.ClassBreaksRenderer(null, rendConfig.Field);

        // Classbreak 1
        renderer.addBreak({
            minValue: rendConfig.ClassBreak1,
            maxValue: rendConfig.ClassBreak2,
            symbol: new esri.symbol.SimpleFillSymbol().setColor(new dojo.Color("#" + rendConfig.ClassBreak1Color)),
            label: rendConfig.ClassBreak1Label
        });

        // Classbreak 2
        renderer.addBreak({
            minValue: rendConfig.ClassBreak2,
            maxValue: rendConfig.ClassBreak3,
            symbol: new esri.symbol.SimpleFillSymbol().setColor(new dojo.Color("#" + rendConfig.ClassBreak2Color)),
            label: rendConfig.ClassBreak2Label
        });

        // Classbreak 3
        renderer.addBreak({
            minValue: rendConfig.ClassBreak3,
            maxValue: rendConfig.ClassBreak4,
            symbol: new esri.symbol.SimpleFillSymbol().setColor(new dojo.Color("#" + rendConfig.ClassBreak3Color)),
            label: rendConfig.ClassBreak3Label
        });

        // Classbreak 4
        renderer.addBreak({
            minValue: rendConfig.ClassBreak4,
            maxValue: rendConfig.ClassBreak5,
            symbol: new esri.symbol.SimpleFillSymbol().setColor(new dojo.Color("#" + rendConfig.ClassBreak4Color)),
            label: rendConfig.ClassBreak4Label
        });

        // Classbreak 5
        renderer.addBreak({
            minValue: rendConfig.ClassBreak5,
            // ***************************************************************
            // Using "Infinity" prevents the print service from being able to
            // print thematic layers, so we use some arbitrarily large value instead.
            //maxValue: Infinity,
            maxValue: 400000000000,
            // ***************************************************************
            symbol: new esri.symbol.SimpleFillSymbol().setColor(new dojo.Color("#" + rendConfig.ClassBreak5Color)),
            label: rendConfig.ClassBreak5Label
        });

        return renderer;
    }

    function _createCategoryClassBreaksRenderer(rendConfig, categoryBreaks) {
        var symbol = new esri.symbol.SimpleFillSymbol();
        symbol.setColor(new dojo.Color([150, 150, 150, 0.5]));
        //var renderer = new esri.renderer.ClassBreaksRenderer(symbol, rendConfig.Field);
        var renderer = new esri.renderer.ClassBreaksRenderer(null, rendConfig.Field);

        if (categoryBreaks==null || categoryBreaks.Breaks==null || categoryBreaks.Breaks.length==0)
            return null;

        for (var j = 0; j < categoryBreaks.Breaks.length; j++) {
            renderer.addBreak({
                minValue: parseInt(categoryBreaks.Breaks[j].Value),
				// Note: ESRI does not allow min/max to be the same.
                maxValue: parseInt(categoryBreaks.Breaks[j].Value)+1,
                symbol: new esri.symbol.SimpleFillSymbol().setColor(new dojo.Color("#" + categoryBreaks.Breaks[j].Color)),
                label: (categoryBreaks.Breaks[j].Label!=null) ? categoryBreaks.Breaks[j].Label : categoryBreaks.Breaks[j].Value
            });
        }

        return renderer;
    }

    function _createPointRenderer(rendConfig) {
        // *******************************************************************
        // For printing of point layers to work, we need to not only give the
        // full path to the icon/image, but we must have a publically facing
        // server where they reside so the print service can get to them (i.e.
        // so even this will not work when running on "localhost"!!!!!).
        //var iconPath = "./images/icons/" + rendConfig.IconPath;
        var iconPath = "https://" + serverHost + "/cpdmaps/images/icons/" + rendConfig.IconPath;
        // For development purposes, we can test against the production server
        // egis.hud.gov, but not all of the icons were propagated to that server,
        // so it will not work in all cases, so we have to use another icon
        // that is known to exist in PRODUCTION.
        // Part of 536 - THIS IS "THE SWITCH" in question - the upper line 
        // below allows you to test printing and report generation from DEV/TEST
        // while the lower line is what should be used when deploying to PROD.
        //if (serverHost == "localhost" || serverHost == "hwvanad1287.hud.gov" || serverHost == "hwvanat1288.hud.gov") {
        /*if (serverHost == "localhost") {
            //iconPath = "https://egis.hud.gov/cpdmaps/com/caci/assets/icons/x_black_red.png";
            var sTmp = rendConfig.IconPath
            // This deals with those icons that were not propagated to PROD
            // CDBG Acquisition Activities - square_big_green2.png
            // CDBG Economic Development Activities - square_big_yellow.png
            // CDBG Housing Activities - square_big_blue.png
            // CDBG Public Improvements Activities - square_big_orange.png
            // CDBG Public Services Activities - square_big_purple.png
            // Other CDBG Activities - square_big_magenta.png
            // HOME Multifamily Activities - dot_big_green2.png
            // Public Housing Developments - HouseBlue2.png
            // LIHTC Properties - HousePink.png
            // HUD Multifamily Properites - HouseGreen2.png
            if (sTmp == "square_big_green2.png")
                sTmp = "dot_big_green.png";
            else if (sTmp == "square_big_yellow.png")
                sTmp = "dot_big_yellow.png";
            else if (sTmp == "square_big_blue2.png")
                sTmp = "dot_big_blue.png";
            else if (sTmp == "square_big_orange.png")
                sTmp = "dot_big_orange.png";
            else if (sTmp == "square_big_purple.png")
                sTmp = "dot_big_purple.png";
            else if (sTmp == "square_big_magenta.png")
                sTmp = "dot_big_magenta.png";
            else if (sTmp == "dot_big_green2.png")
                sTmp = "dot_big_cyan.png";
            else if (sTmp == "HouseBlue2.png")
                sTmp = "HouseBlue.png";
            else if (sTmp == "HousePink.png")
                sTmp = "HousePurple.png";
            else if (sTmp == "HouseGreen2.png")
                sTmp = "HouseGreen.png";
            iconPath = "https://egis.hud.gov/cpdmaps/com/caci/assets/icons/" + sTmp;
        }*/
        // *******************************************************************
        var symbol = new esri.symbol.PictureMarkerSymbol(iconPath, rendConfig.Width, rendConfig.Width);
        var renderer = new esri.renderer.SimpleRenderer(symbol);
        return renderer;
    }

    // Use this one for ACTUAL polyline layers (e.g. "Transit Lines"), and not outline
    // layers (which are polygons with invisible fill like "Qualified Census Tracts").
    function _createLineRenderer(rendConfig) {
        var symbol = new esri.symbol.SimpleLineSymbol(esri.symbol.SimpleLineSymbol.STYLE_SOLID,
                                                        new dojo.Color("#" + rendConfig.Color),
                                                        rendConfig.Width);
        var renderer = new esri.renderer.SimpleRenderer(symbol);
        return renderer;
    }

    // Use this one for ACTUAL outline layers (which are polygons with invisible fill
    // like "Qualified Census Tracts"), and not polyline layers like "Transit Lines".
    function _createOutlineRenderer(rendConfig) {
        var outline = new esri.symbol.SimpleLineSymbol(esri.symbol.SimpleLineSymbol.STYLE_SOLID,
                                                       new dojo.Color("#" + rendConfig.Color), rendConfig.Width);
        var symbol = new esri.symbol.SimpleFillSymbol(esri.symbol.SimpleFillSymbol.STYLE_NULL,outline,
                                                        new dojo.Color("#" + rendConfig.Color));
        var renderer = new esri.renderer.SimpleRenderer(symbol);
        return renderer;
    }

    function _createFillRenderer(rendConfig) {
        var symbol = new esri.symbol.SimpleFillSymbol(esri.symbol.SimpleFillSymbol.STYLE_SOLID,
                        new esri.symbol.SimpleLineSymbol(esri.symbol.SimpleLineSymbol.STYLE_SOLID,
                                                         new dojo.Color("#" + rendConfig.Color), rendConfig.Width),
                        new dojo.Color("#" + rendConfig.ClassBreak1Color));
        var renderer = new esri.renderer.SimpleRenderer(symbol);
        return renderer;
    }

    function _createTextRenderer(rendConfig, featureLayer) {
        var font = new esri.symbol.Font(16, esri.symbol.Font.STYLE_NORMAL, esri.symbol.Font.VARIANT_NORMAL, esri.symbol.Font.WEIGHT_BOLD, "Helvetica");
        var textSymbol = new esri.symbol.TextSymbol("", font, new dojo.Color("#" + rendConfig.Color));
        textSymbol.setOffset(0, 0);
        var renderer = new esri.renderer.SimpleRenderer(textSymbol);
        return renderer;

        // Note: also see _createLabelLayer since we are creating a LabelLayer
        // for each Text layer.
    }

    // Creates a LabelLayer for the featureLayer and config/render data passed
    // in.  Pass true for bShow if you want to make the LabelLayer visible.
    function _createLabelLayer(featLayer, renderData, layerConfigData, bShow) {
        if (featLayer == null || renderData == null || map==null)
            return;
        var font = new esri.symbol.Font(16, esri.symbol.Font.STYLE_NORMAL, esri.symbol.Font.VARIANT_NORMAL,
                        esri.symbol.Font.WEIGHT_BOLDER, "Helvetica");
        var textSymbol = new esri.symbol.TextSymbol("", font, new dojo.Color("#" + renderData.Color));
        textSymbol.setOffset(0, 0);
        var labelRenderer = new esri.renderer.SimpleRenderer(textSymbol);
        // we'll use this odd name later to show/hide the label layer.
        var sLayerLabelId = layerConfigData.LayerId + _labelLayerTag;
        var labelLayer = new esri.layers.LabelLayer({ id: sLayerLabelId });
        // Note the use of the Dojo syntax ${<key>} (will be substituted ar runtime
        // with the data from the attribute whose name matches renderData.Field).
        var sDataField = "${" + renderData.Field + "}";
        // "112th Congressional Districts Labels" is a special case in
        // that we need to prepend the State to the District number,
        // and instead of complicating the renderData.Field (which was
        // designed for just one field), we just do it manually here.
        if (layerConfigData.LayerId == "CongDistLabel")
            sDataField = "${ST}${" + renderData.Field + "}";
        labelLayer.addFeatureLayer(featLayer, labelRenderer, sDataField);
        labelLayer.visible = bShow;
        map.addLayer(labelLayer);
    }
});