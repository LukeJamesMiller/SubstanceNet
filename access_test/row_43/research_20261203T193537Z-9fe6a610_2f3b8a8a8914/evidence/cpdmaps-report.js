define([
    "dojo/_base/declare",
    "dijit/Toolbar",
    "dijit/form/Button",
    "esri/map",
    "esri/toolbars/draw",
    "esri/layers/FeatureLayer",
    "esri/layers/GraphicsLayer",
    "esri/tasks/query",
    "esri/symbols/SimpleFillSymbol",
    "esri/symbols/SimpleLineSymbol",
    "esri/renderers/SimpleRenderer",
    "esri/tasks/GeometryService",
    "esri/tasks/LengthsParameters",
    "esri/tasks/AreasAndLengthsParameters",
    "esri/SpatialReference",
    "esri/geometry/Polygon",
    "esri/symbols/Font",
    "esri/symbols/TextSymbol",
    "dojo/_base/Color",
    "esri/graphic",
    "dojo/store/Memory",
    "dojo/request"
], function (declare, Toolbar, Button, Map, Draw, FeatureLayer, GraphicsLayer, Query, SimpleFillSymbol, SimpleLineSymbol,
    SimpleRenderer, GeometryService, LengthsParameters, AreasAndLengthsParameters, SpatialReference, Polygon, Font, TextSymbol, Color, Graphic,
    Memory, request) {

    // Module Variables

    // These are used to display the area/length label on the map when drawing.
    var reportsGeometryService;
    var reportsGeometryCenter;
    var graphicType;

    // 0-based index of whichever page of the wizard is active.
    var _iCurrentPage = 0;

    var graphicsLayer;
    var repTitle = "CPD Maps";
    var repSubTitle = "Consolidated Plan and Continuum of Care Planning Tool";

    var targetLevelsStore;
    // Target Variables
    var drawTargetToolbar, aSelTargets, targetGeoids, targetLayerUrl, targetGeoLevel, targetDataField, targetDisplayField, targetLabel, featLayerTarget, geomForLastTargetChosen;
    // Reference Variables
    var drawRefToolbar, aSelRefTargets, refGeoids, refLayerUrl, refGeoLevel, refDataField, refDisplayField, refLabel, featLayerRef;
    var refLevel = "None";
    
    // IDIS Variables
    var _bExportToIdisChecked = false;
    var _bExportToIdisAvailable = false;

    var tools = new Memory({
        data: [
            { id: "Point", label: "Draw Point on Map to Select Target", cssClass: "toolPoint" },
            { id: "Line", label: "Draw Line on Map to Select Target(s)", cssClass: "toolLine" },
            { id: "FreehandPolyline", label: "Draw Freehand Line on Map to Select Target(s)", cssClass: "toolFreeLine" },
            { id: "Extent", label: "Draw Rectangle on Map to Select Target(s)", cssClass: "toolRect" },
            { id: "Circle", label: "Draw Circle on Map to Select Target(s)", cssClass: "toolCircle" },
            { id: "Polygon", label: "Draw Polygon on Map to Select Target(s)", cssClass: "toolPolygon" },
            { id: "FreehandPolygon", label: "Draw Freehand Polygon on Map to Select Target(s)", cssClass: "toolFreePoly" }
        ]
    });

    var reportSections = new Memory({
        data: [
            { id: "a", label: "Demographics", type: "parent", parent: "0" },
            { id: "a1", label: "Basic Summary", type: "child", parent: "a" },
            { id: "a2", label: "Person-level information", type: "child", parent: "a" },
            { id: "a3", label: "Household-level information", type: "child", parent: "a" },
            { id: "a4", label: "Family-level information", type: "child", parent: "a" },

            { id: "b", label: "Housing needs", type: "parent", parent: "0" },
            { id: "b1", label: "Housing needs", type: "child", parent: "b" },
            { id: "b2", label: "Housing problems", type: "child", parent: "b" },
            { id: "b3", label: "Cost burden", type: "child", parent: "b" },
            { id: "b4", label: "Crowding", type: "child", parent: "b" },

            { id: "c", label: "Housing Supply", type: "parent", parent: "0" },
            { id: "c1", label: "Summary of housing stock characteristics", type: "child", parent: "c" },
            { id: "c2", label: "Simple tabulations of multiple characteristics", type: "child", parent: "c" },
            { id: "c3", label: "Cross-tabulations of multiple characteristics", type: "child", parent: "c" },

            { id: "d", label: "Economic Context", type: "parent", parent: "0" },
            { id: "d1", label: "Summary information about economic conditions", type: "child", parent: "d" },
            { id: "d2", label: "Simple tabulations of economic conditions", type: "child", parent: "d" },
            { id: "d3", label: "Educational attainment", type: "child", parent: "d" },
            { id: "d4", label: "Business by sector", type: "child", parent: "d" },

            { id: "e", label: "Special needs", type: "parent", parent: "0" },
            { id: "e1", label: "Homelessness", type: "child", parent: "e" },
            { id: "e2", label: "HOPWA", type: "child", parent: "e" }
        ]
    });

    var refLevels = new Memory({
        data: [
            { id: "idRefNone", label: "None (default)", value: "None", type: "ref" },
            { id: "idRefJuris", label: "Jurisdictional (only available if grantee selected using search tool)", value: "Jurisdictional", type: "ref" },
            { id: "idRefCounty", label: "County", value: "County", type: "ref" },
            { id: "idRefState", label: "State", value: "State", type: "ref" },
            { id: "idRefNtnl", label: "National", value: "National", type: "ref" },
            { id: "idRefCustom", label: "Custom", value: "Custom", type: "ref" }
        ]
    });

    // Cyan
    var selTargetsFillSymbol = new SimpleFillSymbol(SimpleFillSymbol.STYLE_NULL,
        new SimpleLineSymbol(SimpleLineSymbol.STYLE_SOLID,
        new Color([0, 255, 255]), 5), null);

    // Orange
    var selRefsFillSymbol = new SimpleFillSymbol(SimpleFillSymbol.STYLE_NULL,
        new SimpleLineSymbol(SimpleLineSymbol.STYLE_SOLID,
        new Color([255, 127, 0]), 5), null);

    // Module Definition
    var report = declare("app.report", null, {
        constructor: function (/*Object*/ args) {
            graphicsLayer = new GraphicsLayer();
            graphicsLayer.name = "Search Results";
            graphicsLayer.setRenderer(new SimpleRenderer(selTargetsFillSymbol));
            map.addLayer(graphicsLayer);

            drawTargetToolbar = new Draw(map);
            drawTargetToolbar.on("draw-end", queryTargetData);
            
            drawRefToolbar = new Draw(map);
            drawRefToolbar.on("draw-end", queryRefDataCustom);

            reportsGeometryService = new GeometryService("https://" + gisHost + "/ArcGIS/rest/services/Geometry/GeometryServer");
            reportsGeometryService.on("areas-and-lengths-complete", _showReportsPolygonAreaAndLength);
            reportsGeometryService.on("lengths-complete", _showReportsPolylineLength);
        },
        init: function () {
            showWaitCursor(true);

            $("#idReportBackBtn").attr("disabled", true);
            $("#idReportFinishBtn").attr("disabled", true);

            targetGeoids = [];
            refGeoids = [];

            getReportConfig();
            
            // Add target tools
            var data = tools.data;
            var toolbarTarget = new Toolbar({}, "idRepTargetTools");
            for (var i = 0; i < data.length; i++) {
                var button = new Button({
                    // note: should always specify a label, for accessibility reasons.
                    // Just set showLabel=false if you don't want it to be displayed normally
                    id: "target"+ data[i].id,
                    label: data[i].label,
                    showLabel: false,
                    iconClass: "toolBtn " + data[i].cssClass,
                    onClick: function (event) {
                        _hideReportsAndHelp();
                        map.disableMapNavigation();
                        // Do not do this here, or it will erase the area/length label for reports.
                        //map.graphics.clear();
                        _hideReportsMeasurements();
                        if ($("#idReportsActionNewArea").prop("checked")) {
                            $("#idRepNumTargetsSel").text("");
                            $("#idRepTargetGeoNames").empty();
                            $("#idRepTargetAreaName").val("");
                            _cleanUpData(false,true);
                        }
                        drawTargetToolbar.activate(this.id.substring(6, this.id.length).toLowerCase());
                        graphicType = this.id.substring(6, this.id.length).toLowerCase();
                    }
                });
                toolbarTarget.addChild(button);
            }

            // Add reference tools
            var toolbarRef = new Toolbar({}, "idRepRefTools");
            for (var i = 0; i < data.length; i++) {
                var button = new Button({
                    // note: should always specify a label, for accessibility reasons.
                    // Just set showLabel=false if you don't want it to be displayed normally
                    id: "ref" + data[i].id,
                    label: data[i].label,
                    showLabel: false,
                    iconClass: "toolBtn " + data[i].cssClass,
                    onClick: function (event) {
                        _hideReportsAndHelp();
                        map.disableMapNavigation();
                        // Do not do this here, or it will erase the area/length label for reports.
                        //map.graphics.clear();
                        _hideReportsMeasurements();
                        if ($("#idRefActionNewArea").prop("checked")) {
                            $("#idRepNumRefSel").text("");
                            $("#idRepRefGeoNames").empty();
                            $("#idRepRefAreaName").val("");
                            _cleanUpData(true, true);
                        }
                        drawRefToolbar.activate(this.id.substring(3, this.id.length).toLowerCase());
                        graphicType = this.id.substring(3, this.id.length).toLowerCase();
                    }
                });
                toolbarRef.addChild(button);
            }

            addRefRadioBtns();
            $("#idRefJuris").prop("disabled", true);
            addCheckBoxes();
            setIdisVars();
            $("#idReportsActionNewArea").prop("checked", true);
            $("#idRefActionNewArea").prop("checked", true);

            if (search != null) {
                if (search.getCurrentGranteeObjectId() != null) {
                    $("#idRefJuris").prop("disabled", false);
                }
            }

            showWaitCursor(false);
        },
        IsDrawingToolActive: function () {
            return _bDrawingToolActive;
        },
        CleanUp: function () {
            _cleanUp();
        },

        HideResults: function () {
            if (graphicsLayer!=null)
                graphicsLayer.hide();
            _hideReportsMeasurements();
        },

        ShowResults: function () {
            if (graphicsLayer != null)
                graphicsLayer.show();
            _showReportsMeasurements();
        }
    });

    // Element Ids for JavaScript DOM manipulation and names are for form field submission.
    // The two are not related. So setting both to the same value is OK, but it is not required.
    function addTargetJurisLevels() {
        // Add target jurisdiction levels
        var data = targetLevelsStore.data;
        var sel = $("#idRepTargetLevelSelect");
        for (var i = 0; i < data.length; i++) {
            var opt = "<option value='" + data[i].GeoLevel + "'>" + data[i].Label + "</option>";
            sel.append(opt);
        }
        
        sel.change(function () {
            var selItem = targetLevelsStore.query({ GeoLevel: this.value })[0];
            setTargetVars(selItem);
            $("#idRepNumTargetsSel").text("");
            $("#idRepTargetGeoNames").empty();
            $("#idRepTargetAreaName").val("");
            _hideReportsMeasurements();
            _cleanUpData(false, true);
        });

        // Set first item as selected in the combo box
        if (data.length > 0) {
            setTargetVars(data[0]);
        }
    }

    function addRefJurisLevels() {
        // Add target jurisdiction levels
        var data = targetLevelsStore.data;
        var sel = $("#idRepRefLevelSelect");
        for (var i = 0; i < data.length; i++) {
            var opt = "<option value='" + data[i].GeoLevel + "'>" + data[i].Label + "</option>";
            sel.append(opt);
        }

        sel.change(function () {
            var selItem = targetLevelsStore.query({ GeoLevel: this.value })[0];
            setRefVars(selItem);
            $("#idRepNumRefSel").text("");
            $("#idRepRefGeoNames").empty();
            $("#idRepRefAreaName").val("");
            _hideReportsMeasurements();
            _cleanUpData(true, true);
        });

        // Set first item as selected in the combo box
        if (data.length > 0) {
            setRefVars(data[0]);
        }
    }

    function addRefRadioBtns() {
        var data = refLevels.data;
        var rBoxCont = $("#idRefRBtnPanel");
        for (var i = 0; i < data.length; i++) {
            var rBtn = $("<input />", { type: "radio", id: data[i].id, value: data[i].value, name: data[i].type });
            rBtn.change(function () {
                if ($("#" + this.id[i].id).prop("checked", true)) {
                    refLevel = this.value;
                    $("#idRepRefAreaName").val("");

                    if (refLevel == "Custom") {
                        $("#idRepCustomRefPanel").show();
                        // part of 516
                        $("#idRepRefLevelSelect").val("TRACT");
                        var selItem = targetLevelsStore.query({ GeoLevel: "TRACT" })[0];
                        setRefVars(selItem);
                        $("#idRepNumRefSel").text("");
                        $("#idRepRefGeoNames").empty();
                        $("#idRepRefAreaName").val("");
                        _hideReportsMeasurements();
                        _cleanUpData(true, true);
                    }
                    else {
                        $("#idRepNumRefSel").text("");
                        $("#idRepRefGeoNames").empty();

                        _hideReportsMeasurements();
                        _cleanUpData(true, true);
                        $("#idRepCustomRefPanel").hide();

                        if (refLevel == "Jurisdictional") {
                            if (search.getCurrentGranteeType() != null) {
                                var selItem = targetLevelsStore.query({ GeoLevel: search.getCurrentGranteeType().toUpperCase() })[0];
                                setRefVars(selItem);
                                queryRefData();
                            }
                        } else if (refLevel == "County" || refLevel == "State" || refLevel == "National") {
                            var selItem = targetLevelsStore.query({ GeoLevel: this.value.toUpperCase() })[0];
                            setRefVars(selItem);
                            queryRefData();
                        }
                    }
                }
            });
            rBoxCont.append(rBtn);
            rBoxCont.append($("<label/>", { text: data[i].label }));
            rBoxCont.append("<br/>");
        }
        $("#idRefNone").prop("checked", true);
    }

    function addCheckBoxes() {
        // Add parent checkboxes
        var parentCboxes = reportSections.query({ type: "parent" });
        for (var i = 0; i < parentCboxes.length; i++) {
            var listElement = $("<li/>");
            // Add a layer item to report sections list.
            var cbox = $("<input />", { type: "checkbox", id: "cbRep" + parentCboxes[i].id, checked: true });
            cbox.change(function () {
                var cBoxList = reportSections.query({ parent: this.id.substring(5, this.id.length) });
                for (var j = 0; j < cBoxList.length; j++) {
                    if ($("#" + this.id).prop("checked"))
                        $("#cbRep" + cBoxList[j].id).prop("checked", true);
                    else
                        $("#cbRep" + cBoxList[j].id).prop("checked", false);
                };
            });
            listElement.append(cbox);
            listElement.append($("<label/>", { text: parentCboxes[i].label }));

            $("#reportsCboxList").append(listElement);
            $("#reportsCboxList").append($("<ul/>", { id: "cBoxList" + parentCboxes[i].id, "class": "shiftRight" }));
        }

        for (var i = 0; i < parentCboxes.length; i++) {
            var cBoxList = reportSections.query({ parent: parentCboxes[i].id });
            for (var j = 0; j < cBoxList.length; j++) {
                // Add a layer item to report sections list.
                var listElement = $("<li/>");

                var childCbox = $("<input />", { type: "checkbox", id: "cbRep" + cBoxList[j].id, checked: true });
                childCbox.change(function () {
                    var p = $("#" + this.id).closest("ul");
                    var parentId = null;
                    if (p != null && p.length > 0 && p[0] != null && p[0].id != null && p[0].id.length > 8) {
                        parentId = p[0].id.substring(8, p[0].id.length);
                        if ($("#" + this.id).prop("checked"))
                            // Check the parent automatically when user checks the checkbox
                            $("#cbRep" + parentId).prop('checked', true);
                        else {
                            var cBoxSiblingList = reportSections.query({ parent: parentId });
                            var bSiblingsChecked = false;
                            for (var m = 0; m < cBoxSiblingList.length; m++) {
                                if (("cbRep"+cBoxSiblingList[m].id)!=this.id && $("#cbRep" + cBoxSiblingList[m].id).prop("checked"))
                                    bSiblingsChecked = true;
                            }
                            // Uncheck the parent when the user unchecks the checkbox 
                            // if no other checkboxes in the group are checked.
                            if (!bSiblingsChecked)
                                $("#cbRep" + parentId).prop('checked', false);
                        }
                    }
                });
                listElement.append(childCbox);

                listElement.append($("<label/>", { text: cBoxList[j].label }));
                $("#cBoxList" + parentCboxes[i].id).append(listElement);
            }
        }
    } 

    function setTargetVars(item) {
        targetLayerUrl = "https://" + item.MapSvcServer + "/ArcGIS/rest/services/" + item.MapSvcFolder + "/" +
            item.MapSvcName + "/MapServer/" + item.MapSvcLayer;
        targetGeoLevel = item.GeoLevel;
        targetDataField = item.DataField;
        targetDisplayField = item.DisplayField;
        targetLabel = item.Label;
        featLayerTarget = new FeatureLayer(targetLayerUrl, {
            outFields: ["*"]
        });
    }

    function setRefVars(item) {
        refLayerUrl = "https://" + item.MapSvcServer + "/ArcGIS/rest/services/" + item.MapSvcFolder + "/" +
            item.MapSvcName + "/MapServer/" + item.MapSvcLayer;
        refGeoLevel = item.GeoLevel;
        refDataField = item.DataField;
        refDisplayField = item.DisplayField;
        refLabel = item.Label;
        featLayerRef = new FeatureLayer(refLayerUrl, {
            outFields: ["*"]
        });
    }
    
    function getReportConfig() {
        request("https://" + serverHost+ "/CpdWebServicesJs/Acs/ReportService/reportConfig", {
            handleAs: "json",
            headers: {
                "Accept": "application/json",
                "Content-Type": "application/json"
            }
        }).then(
            function (retData) {
                targetLevelsStore = new Memory({
                    data: retData
                });
                addTargetJurisLevels();
                addRefJurisLevels();
            },
            function (error) {
                //alert(error);
                showWaitCursor(false);
                alert("Sorry, there was an error while getting the report configuration information.  Please try again.");
            }
        );
    }

    function _showReportsPolygonAreaAndLength(event) {
        var result = event.result;
        if (reportsGeometryCenter == null)
            return;
        //TODO: convert to sq. mi!
        var labelStr;
        var A = result.areas[0];
        var P = result.lengths[0];
        labelStr = "Area: " + result.areas[0].toFixed(3) + " sq mile";
        labelStr += "\n";

        if (graphicType == "extent") {
            var longSide = (P+(Math.sqrt(P*P-(16*A))))/4;
            var shortSide = (P - (Math.sqrt(P * P - (16 * A)))) / 4;
            labelStr += longSide.toFixed(3) + " x " + shortSide.toFixed(3) + " mile";
        }
        else if (graphicType == "circle") {
            var r = Math.sqrt(A / Math.PI);
            labelStr += "Radius: " + r.toFixed(3) + " " + " mile";
        }
        else {
            labelStr += "Distance: " + result.lengths[0].toFixed(3) + " mile";
        }
        _showReportsMeasurements(labelStr);
    }

    function _showReportsPolylineLength(event) {
        var result = event.result;
        if (reportsGeometryCenter == null)
            return;
        //TODO: convert to mi!
        var labelStr = "Distance: " + result.lengths[0].toFixed(3) + " mile";
        _showReportsMeasurements(labelStr);
    }

    var _reportsMeasureLabelGraphic = null;

    function _showReportsMeasurements(labelStr) {
        var font = new Font("12px", esri.symbol.Font.STYLE_NORMAL, esri.symbol.Font.VARIANT_NORMAL, esri.symbol.Font.WEIGHT_NORMAL, "Arial");
        var textSymbol = new TextSymbol(
              labelStr,
              font, new dojo.Color([0, 0, 0])
            );
        _reportsMeasureLabelGraphic = new esri.Graphic(reportsGeometryCenter, textSymbol);
        map.graphics.add(_reportsMeasureLabelGraphic);
    }

    function _hideReportsMeasurements() {
        if (_reportsMeasureLabelGraphic != null)
            map.graphics.remove(_reportsMeasureLabelGraphic);
    }

    function _updateReportsMeasurements(event) {
        if (event.geometry.type == "extent" || event.geometry.type == "polygon" ) {
            var poly;
            if (event.geometry.type == "polygon" ) {
                poly = event.geometry;
                reportsGeometryCenter = poly.getCentroid()
            }
            else if (event.geometry.type == "extent") {
                var extent = event.geometry;
                reportsGeometryCenter = extent.getCenter();
                poly = new Polygon(new SpatialReference({ wkid: 3857 }));
                poly.addRing([[extent.xmin, extent.ymin], [extent.xmin, extent.ymax], [extent.xmax, extent.ymax], [extent.xmax, extent.ymin], [extent.xmin, extent.ymin]]);
            }

            //setup the parameters for the areas and lengths operation
            var areasAndLengthParams = new AreasAndLengthsParameters();
            areasAndLengthParams.lengthUnit = esri.tasks.GeometryService.UNIT_STATUTE_MILE;
            areasAndLengthParams.areaUnit = esri.tasks.GeometryService.UNIT_SQUARE_MILES;
            reportsGeometryService.simplify([poly], function (simplifiedGeometries) {
                areasAndLengthParams.polygons = simplifiedGeometries;
                reportsGeometryService.areasAndLengths(areasAndLengthParams);
            });
        }

        if (event.geometry.type == "polyline") {
            var lengthParams = new LengthsParameters();
            lengthParams.lengthUnit = GeometryService.UNIT_STATUTE_MILE;
            lengthParams.geodesic = true;
            lengthParams.polylines = [event.geometry];
            reportsGeometryService.lengths(lengthParams);
            reportsGeometryCenter = event.geometry.getExtent().getCenter();
        }
    }

    function queryTargetData(event) {
        drawTargetToolbar.deactivate();
        map.enableMapNavigation();      
        _updateReportsMeasurements(event);
        var query = new Query();
        query.geometry = event.geometry;
        query.spatialRelationship = Query.SPATIAL_REL_INTERSECTS;
        // query.outSpatialReference = {wkid:102100};
        query.outSpatialReference = map.spatialReference;
        query.outFields = ["*"];

        // This will be used for querying non custom ref data on reference page
        geomForLastTargetChosen = event.geometry;
        _cleanUpData(false, $("#idReportsActionNewArea").prop("checked"));

        featLayerTarget.queryFeatures(query, queryTargetFeatSuccess, queryFeatFault);
    }

    function queryRefData() {
        var query = new Query();
        query.geometry = geomForLastTargetChosen;
        query.spatialRelationship = Query.SPATIAL_REL_INTERSECTS;
        // query.outSpatialReference = {wkid:102100};
        query.outSpatialReference = map.spatialReference;
        query.outFields = ["*"];
        // part of 516
        _cleanUpData(true, true);

        featLayerRef.queryFeatures(query, queryRefFeatSuccess, queryFeatFault);
    }

    function queryRefDataCustom(event) {
        drawRefToolbar.deactivate();
        map.enableMapNavigation();
        _updateReportsMeasurements(event);
        var query = new Query();
        query.geometry = event.geometry;
        query.spatialRelationship = Query.SPATIAL_REL_INTERSECTS;
        // query.outSpatialReference = {wkid:102100};
        query.outSpatialReference = map.spatialReference;
        query.outFields = ["*"];

        _cleanUpData(true,$("#idRefActionNewArea").prop("checked"));

        featLayerRef.queryFeatures(query, queryRefCustomFeatSuccess, queryFeatFault);
    }

    // Will remove any graphics added to the graphics layer for the targets features
    // passed in, and zero out the geoIds array associated with them if isNewArea is
    // true.  Pass the symbol used to create the graphic (this is used to prevent the 
    // removal of the ref polygon when removing the target polygon and vice versa in 
    // those cases where the user included the same feature in both the target data, 
    // and the reference data).  If the associated "New Area" action radio button is 
    // checked, pass true for isNewArea (otherwise, this will remove data that we 
    //still need).
    function _cleanUpData(isRefData, isNewArea) {
        var targetFeatures = (isRefData) ? aSelRefTargets : aSelTargets;
        var geoIds = (isRefData) ? refGeoids : targetGeoids;
        if (targetFeatures != null) {
            var graphics = null;
            var bFound = false;
            var j = 0;
            var g = null;
            var symbol = (isRefData) ? selRefsFillSymbol : selTargetsFillSymbol;
            for (var i = 0; i < targetFeatures.length; i++) {
                graphics = graphicsLayer.graphics;
                bFound = false;
                j = 0;
                while (!bFound && j < graphics.length) {
                    g = graphics[j];
                    if (g.geometry == targetFeatures[i].geometry && g.symbol == symbol) {
                        graphicsLayer.remove(g);
                        bFound = true;
                    }
                    j++;
                }
            }
        }
        if (isNewArea) {
            // note that due to how referencing in javascript with objects,
            // we cannot use targetFeatures directly here to clean up the data.
            if (isRefData) {
                aSelRefTargets = null;
                refGeoids = [];
            }
            else {
                aSelTargets = null;
                targetGeoids = [];
            }
        }
    }

    function queryTargetFeatSuccess(featureSet) {
        // part of fix for 504
        if (featureSet != null && featureSet.features != null && featureSet.features.length == 0) {
            showWaitCursor(false);
            alert(sNothingWasFoundHere);
            _restoreReportsAndHelp();
            return;
        }

        // part of fix 527 and 528
        targetGeoids = [];
        if (aSelTargets == null)
            aSelTargets = new Array();
        if ($("#idReportsActionNewArea").prop("checked")) {
            aSelTargets = featureSet.features;
        }
        else if ($("#idReportsActionAddToArea").prop("checked")) {
            // add any new ones that the user included
            for (var j = 0; j < featureSet.features.length; j++) {
                if (!isInFeaturesArray(aSelTargets, featureSet.features[j], targetDataField))
                    aSelTargets.push(featureSet.features[j]);
            }
        }
        else if ($("#idReportsActionRemoveFromArea").prop("checked")) {
            // remove items in featureSet.features from aSelTargets if found
            var tempList = new Array;
            for (var k = 0; k < aSelTargets.length; k++) {
                if (!isInFeaturesArray(featureSet.features, aSelTargets[k], targetDataField))
                    tempList.push(aSelTargets[k]);
            }
            aSelTargets = tempList;
        }

        if (aSelTargets.length == 1 && $("#idRepTargetAreaName").val() == "")
            formatAreaName("idRepTargetAreaName", aSelTargets[0].attributes[targetDisplayField], targetLabel);
        $("#idRepNumTargetsSel").text(aSelTargets.length);

        var sel = $("#idRepTargetGeoNames");
        sel.empty();

        for (var i = 0; i < aSelTargets.length; i++) {
            graphicsLayer.add(new Graphic(aSelTargets[i].geometry, selTargetsFillSymbol));
            targetGeoids.push(aSelTargets[i].attributes[targetDataField]);

            var opt = '<option value="' + aSelTargets[i].attributes[targetDataField] + '">' +
                //aSelTargets[i].attributes[targetDisplayField] + '</option>';
                aSelTargets[i].attributes[targetDataField] + '</option>';
            sel.append(opt);
        }
        _restoreReportsAndHelp();
        if (!_bExportToIdisAvailable)
            $("#idReportFinishBtn").attr("disabled", false);
    }

    function queryRefFeatSuccess(featureSet) {
        aSelRefTargets = featureSet.features;

        // part of fix 527 and 528
        refGeoids = [];

        for (var i = 0; i < aSelRefTargets.length; i++) {
            refGeoids.push(aSelRefTargets[i].attributes[refDataField]);
        }

        if (aSelRefTargets.length>0 && $("#idRepRefAreaName").val()=="")
            formatAreaName("idRepRefAreaName", aSelRefTargets[0].attributes[refDisplayField], refLabel);
    }

    function queryRefCustomFeatSuccess(featureSet) {
        // part of fix for 504
        if (featureSet != null && featureSet.features != null && featureSet.features.length == 0) {
            showWaitCursor(false);
            alert(sNothingWasFoundHere);
            _restoreReportsAndHelp();
            return;
        }

        // part of fix 527 and 528
        refGeoids = [];

        if (aSelRefTargets == null)
            aSelRefTargets = new Array();
        if ($("#idRefActionNewArea").prop("checked"))
            aSelRefTargets = featureSet.features;
        else if ($("#idRefActionAddToArea").prop("checked")) {
            // add any new ones that the user included
            for (var j = 0; j < featureSet.features.length; j++) {
                if (!isInFeaturesArray(aSelRefTargets, featureSet.features[j], refDataField))
                    aSelRefTargets.push(featureSet.features[j]);
            }
        }
        else if ($("#idRefActionRemoveFromArea").prop("checked")) {
            // remove items in featureSet.features from aSelRefTargets if found
            var tempList = new Array;
            for (var k = 0; k < aSelRefTargets.length; k++) {
                if (!isInFeaturesArray(featureSet.features, aSelRefTargets[k], refDataField))
                    tempList.push(aSelRefTargets[k]);
            }
            aSelRefTargets = tempList;
        }

        if (aSelRefTargets.length == 1 && $("#idRepRefAreaName").val() == "")
            formatAreaName("idRepRefAreaName", aSelRefTargets[0].attributes[refDisplayField], refLabel);
        $("#idRepNumRefSel").text(aSelRefTargets.length);

        var sel = $("#idRepRefGeoNames");
        sel.empty();

        for (var i = 0; i < aSelRefTargets.length; i++) {
            graphicsLayer.add(new Graphic(aSelRefTargets[i].geometry, selRefsFillSymbol));
            refGeoids.push(aSelRefTargets[i].attributes[refDataField]);

            var opt = '<option value="' + aSelRefTargets[i].attributes[refDataField] + '">' +
                //aSelRefTargets[i].attributes[refDisplayField] + '</option>';
                aSelRefTargets[i].attributes[refDataField] + '</option>';
            sel.append(opt);
        }
        _restoreReportsAndHelp();
    }

    function getCheckBoxValues() {
        var retValues = "";

        var parentCboxes = reportSections.query({ type: "parent" });
        for (var i = 0; i < parentCboxes.length; i++) {
            retValues += $("#cbRep" + parentCboxes[i].id).prop("checked") ? "1" : "0";
        }

        for (var j = 0; j < parentCboxes.length; j++) {
            var cBoxList = reportSections.query({ parent: parentCboxes[j].id });
            for (var k = 0; k < cBoxList.length; k++) {
                retValues += $("#cbRep" + cBoxList[k].id).prop("checked") ? "1" : "0";
            }
        }
        return retValues;
    }

    // This is used to re-show the Help if it was visible before the user invoked
    // a drawing tool.
    var _bHelpWasVisible = false;

    // This is used to prevent the IdentifyTasks from starting when the user clicks
    // on the map while either drawing tool is active.
    var _bDrawingToolActive = false;

    // Will show the reports widget, and will show its help widget if it was 
    // visible before.  Called after the user completes using a drawing tool.
    function _restoreReportsAndHelp() {
        _bDrawingToolActive = false;
        showWidget("reportsContainer");
        if (_bHelpWasVisible)
            showWidget("reportsHelpContainer");
    }

    // Will hide the reports and its help widget.  Called when the user invokes a 
    // drawing tool.
    function _hideReportsAndHelp() {
        _bDrawingToolActive = true;
        _bHelpWasVisible = $("#reportsHelpContainer").is(':visible');
        $("#reportsContainer").hide();
        $("#reportsHelpContainer").hide();
    }

    function queryFeatFault(err) {
        _restoreReportsAndHelp();
        alert(err.description);
    }

    // Removes any polygons, measurements that were drawn on the screen, etc.
    function _cleanUp() {
        targetGeoids = [];
        refGeoids = [];
        graphicsLayer.clear();
        $("#idRepTargetAreaName").val("");
        $("#idRepNumTargetsSel").text("");
        var sel = $("#idRepTargetGeoNames");
        sel.empty();
        // Fix for 478
        $("#idRefNone").prop("checked", true);
        $("#idRepRefAreaName").val("");
        $("#idRepNumRefSel").text("");
        var sel2 = $("#idRepRefGeoNames");
        sel2.empty();
        _iCurrentPage = 0;
        _setWizardTitleAndButtons();
        $("#reportSubPanel0").show();
        $("#reportSubPanel1").hide();
        $("#reportSubPanel2").hide();
        $("#reportSubPanel3").hide();
        $("#idReportsActionNewArea").prop("checked", true);
        $("#idRefActionNewArea").prop("checked", true);
        _hideReportsMeasurements();
    }

    // Checks or uncheck all the checkboxes on the third page of the wizard based
    // on the value passed in for bCheck (e.g. true or false).
    function _checkAllCheckBoxValues(bCheck) {
        var parentCboxes = reportSections.query({ type: "parent" });
        for (var i = 0; i < parentCboxes.length; i++) {
            $("#cbRep" + parentCboxes[i].id).prop("checked", bCheck);
        }

        for (var j = 0; j < parentCboxes.length; j++) {
            var cBoxList = reportSections.query({ parent: parentCboxes[j].id });
            for (var k = 0; k < cBoxList.length; k++) {
                $("#cbRep" + cBoxList[k].id).prop("checked", bCheck);
            }
        }
    }

    $("#idReportsUncheckAll").click(function () {
        _checkAllCheckBoxValues(false);
    });

    $("#idReportsCheckAll").click(function () {
        _checkAllCheckBoxValues(true);
    });

    $("#idReportHelpBtn").click(function () {
        showWidget("reportsHelpContainer");
    });

    $("#idReportFinishBtn").click(function () {
        if (_bExportToIdisChecked)
            exportToIdis(targetGeoids);
        else
            getReport(targetGeoids, refGeoids);
    });
    
    $("#idReportNextBtn").click(function () {
        if (_iCurrentPage == 0) {
            if (targetGeoids.length == 0) {
                alert("Please select one or more targets.  See the Help for more information.");
                return;
            }
            if ($("#idRepTargetAreaName").val() == "") {
                alert("Please enter a name for the area.");
                setFocusTo("#idRepTargetAreaName");
                return;
            }
        }

        if (_iCurrentPage == 1)
        {
            if (refLevel != "None") {
                if ($("#idRepRefAreaName").val() == "") {
                    alert("Please enter a name for the area.");
                    setFocusTo("#idRepRefAreaName");
                    return;
                }
            }

            if (refLevel == "Custom") {
                if (refGeoids.length == 0) {
                    alert("Please select one or more targets.  See the Help for more information.");
                    return;
                }
            }
        }

        var panel;
        if (_iCurrentPage == 0 && _bExportToIdisChecked)
            panel = 3;
        else
            panel = _iCurrentPage + 1;

        if (panel <= 3) {
            $("#reportSubPanel" + _iCurrentPage).hide();
            _iCurrentPage = panel;
            $("#reportSubPanel" + _iCurrentPage).show();
        }

        _hideReportsMeasurements();
        _setWizardTitleAndButtons();
    });

    $("#idReportBackBtn").click(function () {
        var panel;
        if (_iCurrentPage == 3 && _bExportToIdisChecked)
            panel = 0;
        else
            panel = _iCurrentPage - 1;

        if (panel >= 0) {
            $("#reportSubPanel" + _iCurrentPage).hide();
            _iCurrentPage = panel;
            $("#reportSubPanel" + _iCurrentPage).show();
        }

        _hideReportsMeasurements();
        _setWizardTitleAndButtons();
    });

    // Will set the title of the reportsContainer <h5> element to the appropriate
    // title for whichever page is active (this allows us to remove some of the 
    // on-screen instructions in order to reduce the size of the Reports wizard).
    function _setWizardTitleAndButtons() {
        var sNewTitle = null;
        if (_iCurrentPage == 0) {
            sNewTitle = "Reports - Create Target Area";
        }
        else if (_iCurrentPage == 1) {
            sNewTitle = "Reports - Create a Reference Area";
        }
        else if (_iCurrentPage == 2) {
            sNewTitle = "Reports - Choose the Topics to Include in the Report";
        }
        else if (_iCurrentPage == 3) {
            sNewTitle = "Reports - Set the Report Title and Subtitle";
            if (_bExportToIdisChecked)
                sNewTitle = "Reports - Select Section to Export to Con Plan";
        }

        $("#idReportNextBtn").attr("disabled", (_iCurrentPage==3));
        $("#idReportBackBtn").attr("disabled", (_iCurrentPage == 0));
        $("#idReportFinishBtn").attr("disabled", false);
        if (_bExportToIdisChecked && selConPlanTable == null)
            $("#idReportFinishBtn").attr("disabled", true);

        $("#reportsContainerTitle").text(sNewTitle);
    }

    function getReportTitle() {
        var title = $("#idTextRepTitle").val();
        return title.length > 0 ? title : repTitle;
    }

    function getReportSubTitle() {
        var subTitle = $("#idTextRepSubTitle").val();
        return subTitle.length > 0 ? subTitle : repSubTitle;
    }

    function getReport(targetGeoIds, refGeoids) {
        if (print != null) {
            showWaitCursor(true);
            var printTask = print.getPrintTask();
            var printParams = print.getPrintParams("png8", 175);
            printTask.execute(printParams, function (result) {
                var docUrl = result.url;
                exportExcel(docUrl, targetGeoIds, refGeoids)
            });
        }
    }

    function exportExcel(docUrl, targetGeoIds, refGeoids) {
        var reqData = {
            "Image": true,
            "MapImageUrl": docUrl,
            "ReferenceAvailable": refGeoids.length > 0,
            "ReferenceData": {
                "GeoIds": refGeoids.length > 0 ? refGeoids : [""],
                "GeoLevel": refGeoLevel,
                "ReportSetName": $("#idRepRefAreaName").val()
            },
            "Sections": getCheckBoxValues(),
            "Subtitle": getReportSubTitle(),
            "TargetData": {
                "GeoIds": targetGeoids,
                "GeoLevel": targetGeoLevel,
                "ReportSetName": $("#idRepTargetAreaName").val()
            },
            "Title": getReportTitle()
        }

        request.post("https://" + serverHost + "/CpdWebServicesJs/ACS/ReportService/export", {
            handleAs: "json",
            data: JSON.stringify(reqData),
            headers: {
                "Accept": "application/json",
                "Content-Type": "application/json"
            }
        }).then(
            function (data) {
                showWaitCursor(false);
                // Depending on what and how a user has their Excel Viewer installed, then
                // this will not work in IE (it opens a new browser window, then closes
                // it immediately).
                //window.open("https://" + serverHost + "/CpdWebServicesJs/" + data + ".xlsx", "window2", "");
                // However, if we do it like this, then at least the new browser window stays 
                // open, and that gives the user a chance to figure out that their Excel viewer 
                // is out of whack.
                var win = window.open("", "window2", "");
                win.location = "https://" + serverHost + "/CpdWebServicesJs/" + data + ".xlsx";
            }, function (err) {
                showWaitCursor(false);
                alert("Sorry, there was an error while generating the report.  Please try again.");
            }, function (evt) {
                // handle a progress event
            }
        );
    }

    //IDIS
    function exportToIdis(targetGeoIds) {
        if (selConPlanTable == null) {
            alert("Please select a section to export to ConPlan.");
            return;
        }

        var reqData = {
            "AcsExport": {
                "Image": false,
                "MapImageUrl": "",
                "ReferenceAvailable": false,
                "ReferenceData": {
                    "GeoIds": [""],
                    "GeoLevel": "",
                    "ReportSetName": ""
                },
                "Sections": getCheckBoxValues(),
                "Subtitle": getReportSubTitle(),
                "TargetData": {
                    "GeoIds": targetGeoids,
                    "GeoLevel": targetGeoLevel,
                    "ReportSetName": $("#idRepTargetAreaName").val()
                },
                "Title": getReportTitle()
            },
            "Category": selConPlanTable.Category,
            "GranteeId": granteeId,
            "RowId": conPlanId,
            "SectionId": planSectionId,
            "SeqNum": seqNum,
            "Table": selConPlanTable.Table,
            "TableGroup": selConPlanTable.TableGroup,
            "Target": target,
            "Type": reqType
        }
        showWaitCursor(true);
        request.post("https://" + serverHost + "/CpdWebServicesJs/Idis/DataService/ConPlan", {
            handleAs: "json",
            data: JSON.stringify(reqData),
            headers: {
                "Accept": "application/json",
                "Content-Type": "application/json"
            }
        }).then(
            function (data) {
                showWaitCursor(false);
                if (data == 1)
                    alert("IDIS Data exported successfully.");
            }, function (err) {
                showWaitCursor(false);
                alert("Sorry, there was an error while exporting to IDIS.  Please try again.");
            }, function (evt) {
                // handle a progress event
            }
        );
    }

    $("#repCBoxExportIdis").click(function () {
        if ($("#repCBoxExportIdis").is(":checked")) {
            _bExportToIdisChecked = true;
            if (selConPlanTable == null)
                $("#idReportFinishBtn").attr("disabled", true);
            $("#panelIdisExport").show();
            $("#panelRepExport").hide();
        }
        else {
            _bExportToIdisChecked = false;
            $("#idReportFinishBtn").attr("disabled", false);
            $("#panelIdisExport").hide();
            $("#panelRepExport").show();
        }
    });

    // Examines the URL of this application to see if it was invoked from IDIS,
    // and if it was, will show the "Export to IDIS" checkbox, etc.  Only needs
    // to be called once from init.
    function setIdisVars() {
        if (isValidIdisReq) {
            getConPlanVariables();
            $("#panelRepExportIdis").show();
            _bExportToIdisAvailable = true;
            $("#idReportFinishBtn").attr("disabled", true);
        } else {
            $("#panelRepExportIdis").hide();
        }
    }

    function getConPlanVariables() {
        request("https://" + serverHost + "/CpdWebServicesJs/Acs/ReportService/conPlanVars", {
            handleAs: "json",
            headers: {
                "Accept": "application/json",
                "Content-Type": "application/json"
            }
        }).then(
            function (retData) {
                conPlanVarsStore = new Memory({
                    data: retData
                });

                // Create radio buttons for ConPlan variables
                createVarsList();
            },
            function (error) {
                alert("Sorry, there was an error getting the Con Plan Variables.  Please try again.");
            }
        );
    }

    function createVarsList() {
        // Add categories
        var data = conPlanVarsStore.data;
        for (var i = 0; i < data.length; i++) {
            $("#conPlanVarsList").append($("<li/>", { text: data[i].Label, "class": "fontBold" }));
            // Add groups
            var groupUl = $("<ul/>", { "class": "shiftRight" })
            var groups = data[i].Groups;
            for (var j = 0; j < groups.length; j++) {
                groupUl.append($("<li/>", { text: groups[j].Label, "class": "fontBold" }));
                // Add tables
                var tablesUl = $("<ul/>", { "class": "shiftRight1" })
                var tables = groups[j].Tables;
                for (var k = 0; k < tables.length; k++) {
                    var listElement = $("<li/>");
                    // Add a layer item to report sections list.
                    var rBtn = $("<input />", { type: "radio", id: "rbRep" + tables[k].Id, name: "ConPlan" });
                    rBtn.change(function () {
                        if ($("#" + this.id).is(":checked")) {
                            selConPlanTable = findTableById(this.id.substring(5));
                            $("#idReportFinishBtn").attr("disabled", false);
                        }
                    });
                    listElement.append(rBtn);
                    listElement.append($("<label/>", { text: tables[k].Table }));
                    tablesUl.append(listElement);
                }
                groupUl.append(tablesUl);
            }
            $("#conPlanVarsList").append(groupUl);
        }
    }

    function findTableById(tableId) {
        var retTable;
        var data = conPlanVarsStore.data;
        for (var i = 0; i < data.length; i++) {
            var groups = data[i].Groups;
            for (var j = 0; j < groups.length; j++) {
                var tables = groups[j].Tables;
                for (var k = 0; k < tables.length; k++) {
                    if (tables[k].Id == tableId) {
                        retTable = tables[k];
                        break;
                    }
                }
            }
        }
        return retTable;
    }

    return report;
});