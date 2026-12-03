/// <reference path="jsapi_vsdoc12_v36.js" />
/// <reference path="jquery-1.9.1.intellisense.js" />

// Support cross domain scripting
jQuery.support.cors = true;

dojo.require("dojox.html.entities");

// Global variables
var map, geocoder, basemapGallery, layerTree, infoPopup, print;
var legendDijit, legendLayerInfos, search;
var mvq, reports, toolkit, upload, tools, analytics;
var serverHost = window.location.host;
var gisHost = serverHost;  //HUD PROD

var soeClassBreaksUrl = "exts/ClassBreaksRestSOE/ClassifyByExtent?";
var gpClassBreaksUrl = "//" + gisHost + "/arcgis/rest/services/classBreaks/GPServer/classBreaks";

var tbarLabelsVisible = true;
var currentGrantee;
var activeLayer;        // the layer for which the layerConfig widget is being shown.
var activeLayerConfigData; // the lyrConfig data for activeLayer
var _activityLayerYearRangeFrom = new Array();
var _activityLayerYearRangeTo = new Array();
var _activityLayerNames = [
            "CDBGAcquisitionActivity",
            "CDBGEconomicDevelopmentActivity",
            "CDBGHousingActivity",
            "CDBGPublicImprovementsActivity",
            "CDBGPublicServicesActivity",
            "CDBGOtherActivity",
            "MultiAct"
];
var _curDataFromLayerNumber = {
    "CDBGAcquisitionActivity" : "1",
    "CDBGEconomicDevelopmentActivity": "2",
    "CDBGHousingActivity": "3",
    "CDBGPublicImprovementsActivity": "4",
    "CDBGPublicServicesActivity": "5",
    "CDBGOtherActivity": "6",
    "MultiAct": "7"
};
// These are used by the "Symbology" radio buttons on the layerConfig widget.
// Note that National breaks are the default/"original".
var _nationalThematicBreaks = new Array();
var _regionalThematicBreaks = new Array();
var _granteeThematicBreaks = new Array();

// Using "Infinity" prevents the print service from being able to 
// print thematic layers, so we use some arbitrarily large value instead.
//var maxBreakValue = Infinity;
var maxBreakValue = 400000000000;
var minBreakValue = -400000000000;    // for layers which support negatives.

var sPleaseSelectALayer = "Please select a layer and/or zoom in";
var sPleaseChooseAGrantee = "Please select a grantee, then try again.";
var sErrorGettingBreaks = "Sorry, there was an issue getting the class breaks.";
var sNothingWasFoundHere = "Sorry, nothing was found here.  Please try again.";

// IDIS Variables
var idisTargets = ["UAT", "PROD", "TRAINING", "DEV"];
var idisReqTypes = ["CP", "AAP", "CPR"];
var conPlanVarsStore, selConPlanTable;
var granteeId, conPlanId, planSectionId, seqNum, uogId, progName, target, reqType;
var isValidIdisReq = false;

$(function () {    
    $("#layersContainer").draggable().resizable({
        resize: function (event, ui) {
            var iHeight = $('#layersContainer').height();
            $('#layerTreeDiv').css({ 'height': (iHeight - 60) + 'px' });
        }
    });
    $("#layerconfigContainer").draggable().resizable({
        resize: function (event, ui) {
            var iHeight = $('#layerconfigContainer').height();
            $('#layerConfigPanel').css({ 'height': (iHeight - 48) + 'px' });
        }
    });
    $("#legendContainer").draggable().resizable();
    $("#reportsContainer").draggable().resizable({
        resize: function (event, ui) {            
            var iHeight = $('#reportsContainer').height();
            $('#reportSubPanel0').css({ 'height': (iHeight - 69) + 'px' });
            $('#reportSubPanel1').css({ 'height': (iHeight - 69) + 'px' });
            $('#reportsCboxList').css({ 'height': (iHeight - 98) + 'px' });
            $('#reportSubPanel2').css({ 'height': (iHeight - 69) + 'px' });
            $('#reportSubPanel3').css({ 'height': (iHeight - 69) + 'px' });
            $('#conPlanVarsList').css({ 'height': (iHeight - 98) + 'px' });
            $('#reportsWizardPanel').css({ 'height': (iHeight - 60) + 'px' });            
        }
    });
    $("#basemapContainer").draggable().resizable();
    $("#printContainer").draggable();
    $("#toolkitContainer").draggable().resizable({
        resize: function (event, ui) {
            var iHeight = $('#toolkitContainer').height();
            $('#toolkitSubPanel').css({ 'height': (iHeight - 69) + 'px' });
            $('#toolkitWizardPanel').css({ 'height': (iHeight - 60) + 'px' });
        }
    });
    $("#targetareaContainer").draggable().resizable({
        resize: function (event, ui) {
            var iHeight = $('#targetareaContainer').height();
            $('#targetareaSubPanelSelect').css({ 'height': (iHeight - 69) + 'px' });
            $('#targetareaWizardPanel').css({ 'height': (iHeight - 60) + 'px' });
        }
    });
    $("#summaryContainer").draggable().resizable();
    $("#mvqContainer").draggable().resizable({
        resize: function (event, ui) {
            var iHeight = $('#mvqContainer').height();
            $('#mvqSubPanel0').css({ 'height': (iHeight - 69) + 'px' });
            $('#mvqSubPanel0a').css({ 'height': (iHeight - 73) + 'px' });
            $('#mvqSubPanel1').css({ 'height': (iHeight - 69) + 'px' });            
            $('#mvqVarsList').css({ 'height': (iHeight - 108) + 'px' });
            $('#mvqSubPanel2').css({ 'height': (iHeight - 69) + 'px' });
            $('#mvqSubPanel2a').css({ 'height': (iHeight - 73) + 'px' });
            $('#mvqSubPanel3').css({ 'height': (iHeight - 69) + 'px' });
            $('#gridMvqResults').css({ 'height': (iHeight - $("#mvqSearchCriteria").height() - 90) + 'px' });
            // Compensate for resize bug in dgrid in Firefox and Chrome.
            if (_bIsNotIE) {
                // TODO: force sort ascending on geoid by simulating click on geoid column header
                // TODO: scroll selected item into view if there is one
            }
            $('#mvqWizardPanel').css({ 'height': (iHeight - 60) + 'px' });
            mvq.GetMVQResultsGrid().resize();
        }
    });
    $("#analyticsContainer").draggable().resizable({
        // will resize the <select> element within the widget
        resize: function (event, ui) {
            var iHeight = $('#analyticsContainer').height();
            $('#analyticsSubPanelList').css({ 'height': (iHeight - 69) + 'px' });
            $('#analyticsConfigPanel').css({ 'height': (iHeight - 69) + 'px' });
            $('#analyticsResultsPanel').css({ 'height': (iHeight - 69) + 'px' });
            $('#analyticsPanel').css({ 'height': (iHeight - 60) + 'px' });
            analytics.GetAnalyticsResultsGrid().resize();
        }
    });
    $("#chooseGranteeContainer").draggable().resizable({
        // will resize the <select> element within the widget
        resize: function (event, ui) {
            //var iNumGranteesFound = $('select#listOfGranteesFound option').length;
            //TODO: deal with slight amount of error here (which causes the gap
            // between the finish button and the bottom to grow slightly as the
            // widget gets larger and larger).
            var iSize = $('#chooseGranteeContainer').height() - 50;
            iSize = Math.round(iSize / 18);
            $('#listOfGranteesFound').attr('size', iSize);
        }
    });
    $("#reportsHelpContainer").draggable().resizable({
        resize: function (event, ui) {
            var iHeight = $('#reportsHelpContainer').height();
            $('#reportsHelpPanel').css({ 'height': (iHeight - 65) + 'px' });
        }
    });
    $("#toolkitHelpContainer").draggable().resizable({
        resize: function (event, ui) {
            var iHeight = $('#toolkitHelpContainer').height();
            $('#toolkitHelpPanel').css({ 'height': (iHeight - 65) + 'px' });
        }
    });
    $("#mvqHelpContainer").draggable().resizable({
        resize: function (event, ui) {
            var iHeight = $('#mvqHelpContainer').height();
            $('#mvqHelpPanel').css({ 'height': (iHeight - 65) + 'px' });
        }
    });
    $("#analyticsHelpContainer").draggable().resizable({
        resize: function (event, ui) {
            var iHeight = $('#analyticsHelpContainer').height();
            $('#analyticsHelpPanel').css({ 'height': (iHeight - 65) + 'px' });
        }
    });
    $("#analyticsMoreInfoContainer").draggable().resizable({
        resize: function (event, ui) {
            var iHeight = $('#analyticsMoreInfoContainer').height();
            $('#analyticsMoreInfoPanel').css({ 'height': (iHeight - 65) + 'px' });
        }
    });

    $("#uploadContainer").draggable().resizable({
        resize: function (event, ui) {
            var iHeight = $('#uploadContainer').height();
            var iWidth = $('#uploadContainer').width();
            $('#uploadPanel').css({ 'height': (iHeight - 25) + 'px' });
            $('#inFile').css({ 'width': (iWidth - 80) + 'px' });
        }
    });

    $("#uploadHelpContainer").draggable().resizable({
        resize: function (event, ui) {
            var iHeight = $('#uploadHelpContainer').height();
            $('#uploadHelpPanel').css({ 'height': (iHeight - 65) + 'px' });
        }
    });

    $("#UploadInfoContainer").draggable().resizable({
        resize: function (event, ui) {
            var iHeight = $('#UploadInfoContainer').height();
            $('#uploadInfoPanel').css({ 'height': (iHeight - 65) + 'px' });
        }
    });
});

// Returns version of Internet Explorer or -1 (indicating use of another browser).
function getInternetExplorerVersion()
{
    var rv = -1; // Return value assumes failure.
    if (navigator.appName == 'Microsoft Internet Explorer') {
        var ua = navigator.userAgent;
        var re = new RegExp("MSIE ([0-9]{1,}[\.0-9]{0,})");
        if (re.exec(ua) != null)
            rv = parseFloat(RegExp.$1);
    }
    return rv;
}
var _bIsNotIE = (-1 == getInternetExplorerVersion());

//Return the virtual directory name
function getBaseUrl() {
    var href = window.location.href.split('/');
    return href[0] + '//' + href[2] + '/' + href[3];
}

// part of 535
// e.g. returns "1000" if passed "1,000"
function removeCommas(s) {
    return s.replace(/,/g, '');
}

// part of 535
// takes a number and returns it as a string with commas at the thousands, etc.
function addCommas(n) {
    if (n == null)
        return "0";
    var parts = n.toString().split(".");
    parts[0] = parts[0].replace(/\B(?=(\d{3})+(?!\d))/g, ",");
    return parts.join(".");
}

// The default zOrder for a div starts from 1000, so we need to start from something
// higher (i.e. at least one higher for each widget that we have) for this trick to work.
// Since we should not have more than a dozen or so widgets, we'll start from 1100 to
// give us plenty of room to grow.
var zOrder = 1100;
function bringToFront(id) {
    $("#" + id).css('zIndex', ++zOrder);
    // There is no apparent way to wire up the onClick event for the dijit.Popup,
    // so we could force the InfoWindow to always be on top like this:
    //if (infoPopup.isShowing)
    //    $("#idInfoWindow").css('zIndex', ++zOrder);
}

function showWaitCursor(bShow) {
    if (bShow)
        $("*").css("cursor", "progress");
    else
        $("*").css("cursor", "default");
}

function showCurrentGrantee() {
    // Note: order is important here!
    $('#summaryContainer').hide();
    if (search != null)
        search.doSelectedGranteeLookup(search.getCurrentGranteeType(), search.getCurrentGranteeId());
    $('#chooseGranteeContainer').hide();
}

function closeGranteeSummary() {
    $('#summaryContainer').hide();
    if (search!=null)
        search.redrawGranteeBoundry(false);
}

function initLayerTree() {
    if (tools != null)
        tools.initLayerTree();
}

// Will show the widget whose id is passed in, and bring it to the front of the
// view stack.  Pass just the id of the container (e.g. "reportsHelpContainer"), and
// no #.
function showWidget(id) {
    $("#" + id).show();
    bringToFront(id);
    // part of 505
    if (id == "mvqContainer" && mvq!=null)
        mvq.ShowResults();
    // part of 515
    else if (id == "toolkitContainer" && toolkit!=null)
        toolkit.ShowResults();
    else if (id == "targetareaContainer" && toolkit != null)
        toolkit.ShowResults();
    // part of 514
    else if (id == "reportsContainer" && reports != null)
        reports.ShowResults();
    else if (id == "analyticsContainer" && analytics != null)
        analytics.ShowResults();
}

function uncheckAllLayers() {
    if (layerTree != null)
        layerTree.uncheckAllLayers();
    $('#idCannedMapsSelect').prop("selectedIndex", 0);
    setFocusTo("#layerTreeDiv");
}

function onClickPrint() {
    if (print != null)
        print.doPrint();
}

function onClickPrintIdis() {
    if (print != null)
        print.doPrintToIdis();
}

// This is required to prevent double clicking on the map from kicking off the
// IdentifyTasks instead of zooming the map in.
function onDblClickMap(evt) {
    // Not really required here, but...
    if (reports != null && reports.IsDrawingToolActive())
        return;
    // Not really required here, but...
    if (toolkit != null && toolkit.IsDrawingToolActive())
        return;
}

function onClickMap(evt) {
    // Note: these must be first!
    if (reports != null && reports.IsDrawingToolActive())
        return;
    if (toolkit != null && toolkit.IsDrawingToolActive())
        return;

    //TODO: check if InfoWindow is already visible, and prevent it from doing
    // another query if it is?

    if (layerTree != null) {
        layerTree.doIdentifyTask(evt);
        //$("#idInfoWindow").css('zIndex', ++zOrder);
        bringToFront('idInfoWindow');
    }
}

function closeReports() {
    if (reports != null)
        // part of fix for 514 (changed to HideResults instead of Cleanup)
        reports.HideResults();
    $('#reportsContainer').hide();
    $('#reportsHelpContainer').hide();
}

var activeToolkitPage = "targetareaContainer";

function closeTargetArea() {
    // remove any polygons added to the map, etc.
    if (toolkit != null) {
        // part of fix for 515 (changed to HideResults instead of Cleanup)
        toolkit.HideResults();
        toolkit.MoveToolkitToTargetArea();
        activeToolkitPage = "targetareaContainer";
        $('#targetareaContainer').hide();
        $('#toolkitHelpContainer').hide();
    }
}

function closeToolkit() {
    if (toolkit != null)
        // part of fix for 515 (changed to HideResults instead of Cleanup)
        toolkit.HideResults();
    activeToolkitPage = "toolkitContainer";
    $('#toolkitContainer').hide();
    $('#toolkitHelpContainer').hide();
}

function closeAnalytics() {
    if (analytics != null)
        analytics.HideResults();
    $('#analyticsContainer').hide();
    $('#analyticsHelpContainer').hide();
    $('#analyticsMoreInfoContainer').hide();
}

function resetAnalytics() {
    if (analytics != null)
        analytics.reset();
    $('#idAnalyticsSelect').prop("selectedIndex", 0);
}

function closeMvq() {
    if (mvq != null) {
        // fix for 505 (removed call to CleanUp, added call to HideResults)
        // mvq.CleanUp();
        mvq.HideResults();
    }
    $('#mvqContainer').hide();
    $('#mvqHelpContainer').hide();
}

function setFocusTo(id) {
    $(id).focus();
    $(id).select();
    $(id).trigger('focus');
    $(id).trigger('click');
}

// http://stackoverflow.com/questions/901115/how-can-i-get-query-string-values
function getParameterByName(name) {
    name = name.replace(/[\[]/, "\\\[").replace(/[\]]/, "\\\]");
    var regex = new RegExp("[\\?&]" + name + "=([^&#]*)"),
        results = regex.exec(location.search);
    return results == null ? "" : decodeURIComponent(results[1].replace(/\+/g, " "));
}

// Examines the URL of this application to see if it was invoked from IDIS,
// and if it was, will show the "Export to IDIS" checkbox, etc.  Only needs
// to be called once from init.
function getIdisParams() {
    var isValidTarget = false;
    var isValidType = false;

    // To test, invoke this application with this example link:
    // http://localhost/CpdMaps/?granteeId=153&cpId=900000000000240&psId=1210200000&seqNum=4&reportId=&uogId=069999&target=TRAINING&type=CP&prog=CDBG

    granteeId = getParameterByName("granteeId");
    conPlanId = getParameterByName("cpId");
    planSectionId = getParameterByName("psId");
    seqNum = getParameterByName("seqNum");
    uogId = getParameterByName("uogId");
    progName = getParameterByName("prog");
    target = getParameterByName("target"); // UAT | PROD | TRAINING | DEV
    reqType = getParameterByName("type"); // CP | AAP | CPR

    if ($.inArray(target, idisTargets) >= 0)
        isValidTarget = true;

    if ($.inArray(reqType, idisReqTypes) >= 0)
        isValidType = true;

    if (granteeId.length > 0 && conPlanId.length > 0 && planSectionId.length > 0 && seqNum.length > 0
        && uogId.length > 0 && progName.length > 0 && isValidTarget && isValidType) {
        isValidIdisReq = true;
    } else {
        isValidIdisReq = false;
    }
}

// Returns true if the feature passed in is in the listOfFeatures.  Pass the name
// of the attibute which has the unique id to check in attributeToCheck (e.g. "UOGID").
function isInFeaturesArray(listOfFeatures, feature, attributeToCheck) {
    if (listOfFeatures == null || listOfFeatures.length==0)
        return false;
    if (feature == null || attributeToCheck == null)
        return true;
    for (var i = 0; i < listOfFeatures.length; i++) {
        if (listOfFeatures[i].attributes!=null && feature.attributes!=null && 
            listOfFeatures[i].attributes[attributeToCheck] == feature.attributes[attributeToCheck])
            return true;
    }
    return false;
}

// This accounts for the height of the toolbar when resizing the map.
function fixMapHeight() {
    var iHeight = $(window).height();
    $('#map').css({ 'height': (iHeight - 40) + 'px' });
}

function onClickSymbologyRadioBtn(radioBtn) {
    if (layerConfig != null)
        layerConfig.onClickSymbologyRadioBtn(radioBtn);
}

function onChangeSearchArea(radioBtn) {
    //alert("radioBtn.id=" + radioBtn.id);
    //alert("radioBtn.value=" + radioBtn.value);
    if (analytics != null)
        analytics.onChangeSearchArea(radioBtn);
}

function onChangeSearchFor(radioBtn) {
    //alert("radioBtn.id=" + radioBtn.id);
    //alert("radioBtn.value=" + radioBtn.value);
    if (analytics != null)
        analytics.onChangeSearchFor(radioBtn);
}

function onChangeMatchType(radioBtn) {
    //alert("radioBtn.id=" + radioBtn.id);
    //alert("radioBtn.value=" + radioBtn.value);
    if (analytics != null)
        analytics.onChangeMatchType(radioBtn);
}

// **************************************************************************
// CAUTION!  These MUST be here (i.e. global), or the InfoWindow formatting
// does not work.
// **************************************************************************
function moneyFormat(value, key, data) {
    if (value == null || value == "Null" || value == "null")
        return "No Data";
    return ("$" + dojo.number.format(value).toString());
}
function percentFormat(value, key, data) {
    if (value == null || value == "Null" || value == "null")
        return "No Data";
    return (dojo.number.format(value, { places: 2 }).toString() + "%");
}
function floatFormat(value, key, data) {
    if (value == null || value == "Null" || value == "null")
        return "No Data";
    return (dojo.number.format(value, { places: 2 }).toString());
}
function integerFormat(value, key, data) {
    if (value == null || value == "Null" || value == "null")
        return "No Data";
    return (dojo.number.format(value).toString());
}
function noNullsFormat(value) {
    if (value == null || value == "Null" || value == "null")
        return "No Data";
    return value.toString();
}

// Adds commas to large numbers where needed...
function _formatNumber(n) {
    var num = new Number(n);
    var s = null;
    if (!isNaN(num))
        var s = num.toFixed(2).toString();

    if (s == null || s.length == 0)
        return "0";
    var iDotIdx = s.indexOf(".");
    var s2 = s;
    if (iDotIdx < 0)
        s2 = s + ".00";
    else if (iDotIdx == (s.length - 1))
        s2 = s + "00";
    else if (iDotIdx == (s.length - 2))
        s2 = s + "0";
    else if (iDotIdx < (s.length - 4))
        s2 = s.substring(0, iDotIdx + 3);

    iDotIdx = s2.indexOf(".") - 3;
    while (iDotIdx > 0) {
        s2 = s2.substring(0, iDotIdx) + "," + s2.substring(iDotIdx);
        iDotIdx -= 3;
    }
    iDotIdx = s2.indexOf(".");
    s2 = s2.replace(".00", "");
    if (s2.length>0 && s2[0]==",")
        s2 = s2.substring(1);
    if (s2.length>1 && s2[0]=="-" && s2[1]==",")
        s2 = "-" + s2.substring(2);

    return s2;
}

function _getBreaksNameFromCode(typeOfBreaksCode) {
    if (typeOfBreaksCode == null)
        return "";
    switch (typeOfBreaksCode) {
        case "E": return "Equal Intervals";
        case "N": return "Natural Breaks";
        case "Q": return "Quantiles";
        case "C": return "Custom";
    }
    return "";
}

function _calculateClassBreaks(featureSet, layer, layerConfigData) {
    if (featureSet == null || featureSet.features == null || featureSet.features.length == 0)
        return null;
    if (layerConfigData == null)
        return null;
    if (layer == null)
        layer = map.getLayer(layerConfigData.LayerId);
    var newBreaks = {};
    var nMax = -1;
    var nMin = Number.MAX_VALUE;
    var nValue = 0;
    var sValue = null;
    var graphic = null;
    var att = null;
    for (var j = 0; j < featureSet.features.length; j++) {
        graphic = featureSet.features[j];
        if (graphic.attributes != null) {
            for (att in graphic.attributes) {
                //sResults += att + "=" + graphic.attributes[att] + "\r\n";
                if (att != null) {
                    sValue = graphic.attributes[att];
                    nValue = parseFloat(sValue);
                    if (!isNaN(nValue)) {
                        if (nValue > nMax)
                            nMax = nValue;
                        if (nValue < nMin)
                            nMin = nValue;
                    }
                }
            }
        }
    }
    var iNumberOfBreaks = parseInt(layerConfigData.NumberOfBreaks);
    var fBreak = (((nMax - nMin) / iNumberOfBreaks) + 0.5); // round up
    var sBreak = fBreak.toString();
    var iBreak = parseInt(sBreak);
    if (iBreak < 1)
        iBreak = 1;
    var iBreak1 = nMin + iBreak;
    var iBreak2 = nMin + (2 * iBreak);
    var iBreak3 = nMin + (3 * iBreak);
    var iBreak4 = nMin + (4 * iBreak);
    if (layerConfigData.AllowNegatives == null || layerConfigData.AllowNegatives.toLowerCase() == "false") {
        newBreaks["break0"] = 0;
        newBreaks["break1"] = iBreak1;
        newBreaks["break2"] = iBreak2;
        newBreaks["break3"] = iBreak3;
        newBreaks["break4"] = iBreak4;
    }
    else {
        newBreaks["break0"] = minBreakValue;
        newBreaks["break1"] = iBreak1;
        newBreaks["break2"] = iBreak2;
        newBreaks["break3"] = iBreak3;
        newBreaks["break4"] = iBreak4;
    }
    return newBreaks;
}

function calcOffset() {
    return (map.extent.getWidth() / map.width);
}

// for 499, 500
function formatAreaName(id, sVal, sType) {
    if (id == null || sType == null)
        return;

    var sLabel = sVal;

    if (sType == "Tract")
        sLabel = "Tract " + sVal;
    else if (sVal != null && sVal.length > 0 && sType == "County" && -1 == sVal.indexOf("County"))
        sLabel = sVal + " County";
    else if (sVal != null && sVal.length > 0 && sType == "State" && -1 == sVal.indexOf("State"))
        sLabel = sVal + " State";
    else if (sVal != null && sVal.length > 0 && sType == "National")
        sLabel = sVal;
    else if (sVal != null && sVal.length > 0 && sType == "County Subdivision")
        sLabel = sVal + " County Subdivision";
    else if (sVal != null && sVal.length > 0 && sType == "Place")
        sLabel = sVal + " (Place)";
    else if (sVal != null && sVal.length > 0 && sType == "CDBG Grantee" && -1 == sVal.indexOf("CDBG Grantee"))
        sLabel = sVal + " (CDBG Grantee)";
    else if (sVal != null && sVal.length > 0 && sType == "ESG Grantee" && -1 == sVal.indexOf("ESG Grantee"))
        sLabel = sVal + " (ESG Grantee)";
    else if (sVal != null && sVal.length > 0 && sType == "HOME Grantee" && -1 == sVal.indexOf("HOME Grantee"))
        sLabel = sVal + " (HOME Grantee)";
    else if (sVal != null && sVal.length > 0 && sType == "HOPWA Grantee" && -1 == sVal.indexOf("HOPWA Grantee"))
        sLabel = sVal + " (HOPWA Grantee)";
    else if (sVal != null && sVal.length > 0 && sType == "CoC" && -1 == sVal.indexOf("CoC"))
        sLabel = sVal + " (CoC)";
    else if (sVal != null && sVal.length > 0 && sType == "UGLG" && -1 == sVal.indexOf("UGLG"))
        sLabel = sVal + " (UGLG)";

    $("#" + id).val("For " + sLabel);
}

require([
    "esri/map",
    "esri/dijit/OverviewMap",
    "esri/dijit/Scalebar",
    "dojo/parser",
    "esri/dijit/Geocoder",
    "esri/dijit/Popup",
    "app/appTools",
    "app/layerTree",
    "app/layerConfig",
    "app/report",
    "app/mvq",
    "app/toolkit",
    "app/search",
    "app/print",
    "app/summary",
    "app/upload",
    "app/analytics",
    "dojo/dom",
    "dojo/_base/Color",
    "esri/symbols/SimpleLineSymbol",
    "esri/tasks/LegendLayer",
    "esri/InfoTemplate",
    "dojo/domReady!"
], function (Map, OverviewMap, Scalebar, parser, Geocoder, Popup, dom, Color, SimpleLineSymbol, LegendLayer, InfoTemplate) {
    parser.parse();
    
    getIdisParams();

    // Instantiate Toolbar (must be first!)
    tools = new app.appTools();
    tools.init();

    // Instantiate InfoWindow (note: this must be before we create the map)
    infoPopup = new esri.dijit.Popup({
        // If you want to fill the polygon, use this:
        //fillSymbol: new esri.symbol.SimpleFillSymbol(esri.symbol.SimpleFillSymbol.STYLE_SOLID,
        //  new esri.symbol.SimpleLineSymbol(esri.symbol.SimpleLineSymbol.STYLE_SOLID,
        //  new dojo.Color([255, 0, 0]), 2),
        //  new dojo.Color([255, 255, 0, 0.25]))
        fillSymbol: new esri.symbol.SimpleLineSymbol(esri.symbol.SimpleLineSymbol.STYLE_SOLID,
            new dojo.Color([0, 255, 255]), 5)
    }, dojo.create("div", { id: "idInfoWindow" }));
    infoPopup.resize(400, 150);
    // Instantiate Map (and Overview map)

    esri.bundle.widgets.legend.NLS_noLegend = sPleaseSelectALayer;

    // These are the LODS from the basemaps we are using from ESRI.
    /*var lods = [
          { "level": 0, "resolution": 156543.033928, "scale": 591657527.591555 },
          { "level": 1, "resolution": 78271.5169639999, "scale": 295828763.795777 },
          { "level": 2, "resolution": 39135.7584820001, "scale": 147914381.897889 },
          { "level": 3, "resolution": 19567.8792409999, "scale": 73957190.948944 },
          { "level": 4, "resolution": 9783.93962049996, "scale": 36978595.474472 },
          { "level": 5, "resolution": 4891.96981024998, "scale": 18489297.737236 },
          { "level": 6, "resolution": 2445.98490512499, "scale": 9244648.868618 },
          { "level": 7, "resolution": 1222.99245256249, "scale": 4622324.434309 },
          { "level": 8, "resolution": 611.49622628138, "scale": 2311162.217155 },
          { "level": 9, "resolution": 305.748113140558, "scale": 1155581.108577 },
          { "level": 10, "resolution": 152.874056570411, "scale": 577790.554289 },
          { "level": 11, "resolution": 76.4370282850732, "scale": 288895.277144 },
          { "level": 12, "resolution": 38.2185141425366, "scale": 144447.638572 },
          { "level": 13, "resolution": 19.1092570712683, "scale": 72223.819286 },
          { "level": 14, "resolution": 9.55462853563415, "scale": 36111.909643 },
          { "level": 15, "resolution": 4.77731426794937, "scale": 18055.954822 },
          { "level": 16, "resolution": 2.38865713397468, "scale": 9027.977411 },
          { "level": 17, "resolution": 1.19432856685505, "scale": 4513.988705 },
          { "level": 18, "resolution": 0.597164283559817, "scale": 2256.994353 },
          { "level": 19, "resolution": 0.298582141647617, "scale": 1128.497176 }
    ];
    var scaleLabels = [];
    for (var i = 0, il = lods.length; i < il; i++) {
        scaleLabels[i] = "1: " + dojo.number.format(lods[i].scale.toFixed());
    }
    */

    map = new Map("map", {
        basemap: "streets",
        extent: new esri.geometry.Extent({ xmin: -19414488.160847314, ymin: 1562308.97237681, xmax: -6891045.446607366, ymax: 9976497.046006775, spatialReference: { wkid: 3857 } }),
        infoWindow: infoPopup,
        //sliderLabels: scaleLabels,
        sliderStyle: "large"
    });
    map.on("click", onClickMap);
    map.on("dbl-click", onDblClickMap);
    map.on("zoom-end", function () {
        var maxOffset = calcOffset();
        if (activeLayer != null)
            activeLayer.setMaxAllowableOffset(maxOffset);
    }); 
 
    var overviewMapDijit = new OverviewMap({
        map: map,
        visible: false
    });
    overviewMapDijit.startup();

    var scalebar = new esri.dijit.Scalebar({
        map: map,
        //attachTo: "bottom-left",
        // "dual" displays both miles and kilmometers
        // "english" is the default, which displays miles
        // use "metric" for kilometers
        scalebarUnit: "dual"
    });

    // Order is important here - This MUST be after the map is created above!
    // Instantiate Print Stuff
    print = new app.print();
    print.init();

    // Instantiate search
    search = new app.search();
    search.init();

    // Instantiate Grantee Summary
    summary = new app.summary();
    summary.init();

    // These are "on demand" in that the user may never use them, so for 
    // performance reasons, we delay their creation until the user clicks 
    // the associated toolbar button.
    // Instantiate Legend (see appTools.js instead)
    // Instantiate Reports (see appTools.js instead)
    // Instantiate Basemap Gallery (see appTools.js instead)
    // Instantiate LayerTree (see appTools.js instead)
    // Instantiate LayerConfig (see appTools.js instead)
    // Instantiate Toolkit (see appTools.js instead)
    // Instantiate MVQ (see appTools.js instead)
    // Instantiate Upload (see appTools.js instead)

    // Hide show toolbar button labels depending on width of browser
    $(window).resize(function () {
        if ($("#idMainToolbar").width() < 1135) {
            if (tbarLabelsVisible) {
                tbarLabelsVisible = false;
                tools.hideLabels();
            }
        }
        else {
            if (!tbarLabelsVisible) {
                tbarLabelsVisible = true;
                tools.showLabels();
            }
        }
        fixMapHeight();
    });

    setFocusTo("#searchField");

    fixMapHeight();

    tools.initLayerTree();
});