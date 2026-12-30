define([
    "dojo/_base/declare",
    "dijit/Toolbar",
    "dijit/form/Button",
    "dojo/dom-style",
    "esri/dijit/BasemapGallery",
    "esri/dijit/Legend",
    "dojo/store/Memory"
], function (declare, Toolbar, Button, domStyle, BasemapGallery, Legend, Memory) {
var toolBtns = new Memory({
        data: [
            {
                id: "idLayersBtn", label: '<div title="Map Layers">Layers</div>', cssClass: "layersBtn", onClick: function () {
                    initLayerTreeIfNeeded();
                    showWidget("layersContainer");
                }
            },
            {
                id: "idLegendBtn", label: '<div title="Map Legend">Legend</div>', cssClass: "legendBtn", onClick: function () {
                    initLegendIfNeeded();
                    showWidget("legendContainer");
                }
            },
            {
                id: "idPrintBtn", label: '<div title="Create PDF">Print</div>', cssClass: "printBtn", onClick: function () {
                    showWidget("printContainer");
                }
            },
            {
                id: "idReportsBtn", label: '<div title="Generate Reports">Reports</div>', cssClass: "reportsBtn", onClick: function () {
                    if (reports == null) {
                        reports = new app.report();
                        reports.init();
                    }
                    showWidget("reportsContainer");
                }
            },
            {
                id: "idToolkitBtn", label: '<div title="Choose Target Area on the Map">Data Toolkit</div>', cssClass: "toolkitBtn", onClick: function () {
                    if (toolkit == null) {
                        toolkit = new app.toolkit();
                        toolkit.init();
                    }
                    // part of 515
                    showWidget(activeToolkitPage);
                }
            },
            {
                id: "idMvqBtn", label: '<div title="Map Query">Map Query</div>', cssClass: "mvqBtn", onClick: function () {
                    if (mvq == null) {
                        showWaitCursor(true);
                        mvq = new app.mvq();
                        mvq.init();
                        showWaitCursor(false);
                    }
                    showWidget("mvqContainer");
                }
            },
            {
                id: "idSummaryBtn", label: '<div title="Grantee Summary">Grantee Summary</div>', cssClass: "summaryBtn", onClick: function () {
                    showWidget("summaryContainer");
                }
            },
            {
                id: "idBasemapBtn", label: '<div title="Select a Basemap">Basemap</div>', cssClass: "basemapBtn", onClick: function () {
                    if (basemapGallery == null) {
                        // add the basemap gallery, in this case we'll display maps from ArcGIS.com.  If
                        // you want to include bing maps, you need to include: "bingMapsKey: yourBingKeyHere,"
                        // after the "showArcGISBasemaps: true," below.
                        showWaitCursor(true);
                        basemapGallery = new BasemapGallery({
                            showArcGISBasemaps: true,
                            map: map
                        }, "basemapGallery");
                        basemapGallery.startup();
                        basemapGallery.on("error", function (msg) {
                            console.log("basemap gallery error:  ", msg);
                        });
                        showWaitCursor(false);
                    }
                    showWidget("basemapContainer");
                }
            },
            /*
            {
                id: "idAnalyticsBtn", label: '<div title="Analytics">Analytics</div>', cssClass: "analyticsBtn", onClick: function () {
                    // Removed at HUD's request, but kept around for testing on local machine.
                    if (serverHost != "localhost") {
                        if (search == null || search.getCurrentGranteeId() == null || search.getCurrentGranteeId().length == 0) {
                            alert("Sorry, in order to use this tool, you must first search for and choose a Grantee.");
                            setFocusTo("#searchField");
                            return;
                        }
                    }
                    //show the HMI cluster layer initially by zooming to grantee & loading the HMI Cluster analytic.
                    initLayerTreeIfNeeded();
                    map.setExtent(search.getCurrentGranteeGraphic().geometry.getExtent().expand(1.0));
                    if (analytics == null) {
                        showWaitCursor(true);
                        analytics = new app.analytics();
                        analytics.init();
                        showWaitCursor(false);
                    }
                    if (!$('#TRF_HMI_CLUSTER').hasClass("jstree-checked")) $('#TRF_HMI_CLUSTER .jstree-checkbox').click(); //hacky, but can't figure out why layerTree.check('#TRF_HMI_CLUSTER') won't work here (or anywhere while loading the analytics widget, really).
                    showWidget("analyticsContainer");
                }
            },
            */
            {
                id: "idMoreInfoBtn", label: '<div title="More Info">More Info</div>', cssClass: "moreInfoBtn", onClick: function () {
                    var win = window.open("", "MoreInfoWin", "");
                    win.location = _sMoreInfoURL;
                }
            }
        ]
    });

    var toolbar;
    var appTools = declare("app.appTools", null, {
        constructor: function (/*Object*/ args) {

        },
        init: function () {
            toolbar = new Toolbar({
                id: "idMainToolbar"
            }, "toolbar");

            addButtons(true);

            // read URL for _sMoreInfoURL from DB
            var appConfigUrl = "https://" + serverHost + "/CpdWebServicesJs/Config/DataService/appConfig/" + "MoreInfoURL";
            $.getJSON(appConfigUrl,
                function (data) {
                    _sMoreInfoURL = data.Value;
                })
            .fail(
                function (jqXHR, textStatus, err) {
                    var error = textStatus + ", " + err;
                    alert("appConfig: Request Failed: " + error);
                });
        },
        showLabels: function () {
            showButtonLabels(true);
        },
        hideLabels: function () {
            showButtonLabels(false);
        },
        initLayerTree: function () {
            initLayerTreeIfNeeded();
        }
    });

    function initLayerTreeIfNeeded() {
        if (layerTree == null) {
            showWaitCursor(true);
            layerTree = new app.layerTree();
            layerTree.init();
            layerConfig = new app.layerConfig();
            layerConfig.init();
            // This is done deep within the layerTree...
            //showWaitCursor(false);
        }
        initLegendIfNeeded();
    }

    function initLegendIfNeeded() {
        if (legendDijit == null) {
            legendLayerInfos = new Array();
            legendDijit = new Legend({
                map: map,
                layerInfos: legendLayerInfos
            }, "legendDiv");
            legendDijit.startup();
            dojo.byId("legendDiv" + "_msg").innerHTML = sPleaseSelectALayer;
        }
    }

    var _sMoreInfoURL = "https://www.hud.gov/offices/cpd/about/conplan/cpdmaps";

    function addButtons(showLblFlag) {
        var data = toolBtns.data;
        for (var i = 0; i < data.length; i++) {
            var button = new Button({
                // note: should always specify a label, for accessibility reasons.
                // Just set showLabel=false if you don't want it to be displayed normally
                id: data[i].id,
                label: data[i].label,
                showLabel: showLblFlag,
                iconClass: "toolBtn " + data[i].cssClass,
                onClick: data[i].onClick,
            }, data[i].id);
            toolbar.addChild(button);
        }
    }

    function showButtonLabels(showLblFlag) {
        var data = toolBtns.data;
        for (var i = 0; i < data.length; i++) {
            dijit.byId(data[i].id).set("showLabel", showLblFlag);
        }
    }

    return appTools;
});