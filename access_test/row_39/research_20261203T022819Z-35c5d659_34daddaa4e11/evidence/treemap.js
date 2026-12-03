var w = 1200,
	h = 800,
	margin = { top: 24, right: 2, bottom: 2, left: 2 },
	topPad = 15,
	otherPad = 2,
	nameXOffset = 3,
	nameYOffset = 3,
	minHeightForName = 12,
	cbColors = colorbrewer.GnBu[5],
	x = d3.scaleLinear()
		.domain([0, w])
		.range([0, w]),
	y = d3.scaleLinear()
		.domain([0, h - margin.top - margin.bottom])
		.range([0, h - margin.top - margin.bottom]),
	color = d3.scaleThreshold()
		.domain([10, 20, 30, 40])
		.range(cbColors),
	staticColor = {
		'state': colorbrewer.Greys[9][3],
		'region': colorbrewer.Greys[9][1]
	},
	dispNum = d3.format(",d"),
	dispPct = d3.format(".1f"),
	root,
	currentNode,
	isZoomed = false,
	hierarchyData;

d3.selectAll("span.legend")
	.data(cbColors)
	.style("background", function (d) { return d; });

//Get selected year on page intial load
var yearSelected = d3.select("#Year").property('value');

//json filename
var dataFile = "snap." + yearSelected + ".json";

//update treemap for this selected year
d3.select("form select").on('change', function () {
	isZoomed = false;
	yearSelected = d3.select(this).property('value');
	dataFile = "snap." + yearSelected + ".json";
	updateTreemap();
});

//Set snappop or totalpop on page intial load
var mapType = d3.select("input[name=view]:checked").property("value")

//Update treemap when switching between snappop or totalpop
d3.selectAll("form input[name=view]").on("change", function () {
	mapType = this.value;
	dataFile = "snap." + yearSelected + ".json";
	updateTreemap()
});

//Check to see if <rect> is snappop or totalpop
function checkIfLeave(d, type) {
    var hasNoChildren = (d.children) ? false : true;
    if (hasNoChildren) {
        if (type == 'snap') {
            return d.snappop * tooSmallBoost(d.name);
        } else {
            return d.totalpop * tooSmallBoost(d.name);
        }
    }
}

//A method to draw the <rect>
function tile(node, x0, y0, x1, y1) {
	d3.treemapBinary(node, 0, 0, w, h);
	for (const child of node.children) {
		child.x0 = x0 + child.x0 / w * (x1 - x0);
		child.x1 = x0 + child.x1 / w * (x1 - x0);
		child.y0 = y0 + child.y0 / h * (y1 - y0);
		child.y1 = y0 + child.y1 / h * (y1 - y0);
	}
}

function tooSmallBoost(name) {
	//The boxes for these states (WY, ND, NH) are too small that they could be clipped (or hidden).  
	//Make these boxes a bit bigger so it will be shown on the treemap	
	if (/(WY)$/.test(name)) return 3.1; //return an arbitrary number, which will make the rectangle larger in case needed
	if (/(ND)$/.test(name)) return 1.5;
	if (/(NH)$/.test(name)) return 1.5;
	return 1;
}

function zoom(event, d) {
	currentD = d;
	//Zoom in if the clicked box has parent (not root)
	if (d.parent) {
		currentNode = d.data;
		if (d.data.type === 'county') {
			if (isZoomed) {
				//If county is already zoomed in, just zoom out since it's the lowest level child
				isZoomed = false
			} else {
				isZoomed = true;
				currentNode = d.parent.data;
			}
		} else {
			isZoomed = true
		}
	} else {
		isZoomed = false;
	}
	updateTreemap();
}

// these functions depend on jQuery, which we are not loading but which is loaded by the Census header includes...
function show_spinner() {
	if ($("#spinner").css('display') == 'none') {
		$("#spinner").show();
	}
}

function hide_spinner() {
	$("#spinner").hide();
}

//Redraw Treemap for selected year or selected snappop/totalpop
function updateTreemap(inputDataFile = dataFile) {
	show_spinner();

	//SVG and tooltip need to be removed and recreated again each time the treemap is updated
	//It will recreate the new treemap (instead of recalculating everything)
	d3.select("#chart div").remove();
	d3.select("#tooltip").remove();  

	//Create an empty svg to place treemap in it later
	var svg = d3.select("#chart").append("div")
		.attr("class", "chart")
		.style("width", w + "px")
		.style("height", h + "px")
		.append("svg")
		.style("width", w + "px")
		.style("height", h + "px")
		.append("g");


	// create a tooltip
	const tooltip = d3.select("body")
		.append("div")
		.attr("id", "tooltip") 
		.style("opacity", 0)	
		.style("background-color", "white")
		.style("border", "solid")
		.style("border-width", "2px")
		.style("border-radius", "5px")
		.style("padding", "5px")
		.style("position", "absolute")

	// tooltip events
	const show_tooltip = function (event, d) {
		tooltip
			.style("opacity", 1)
		d3.select(this)
			.style("opacity", .5)
	};
	const move_tooltip = function (event, d) {
		f = d3.format(",")

		var title = "";
		var displayData = "* Population " + dispNum(d.data.totalpop) + "<br>" +
			"* " + dispNum(d.data.snappop) + " participating in SNAP (" + dispPct(d.data.ratio) + "%)";

		if (mapType == 'snap') {
			title = "<b>" + d.data.name + "</b> (SNAP participants) <br>";
		} else {
			title = "<b>" + d.data.name + "</b> (Total population) <br>";
		}

		var html = d.data.ratio ? title + displayData : "<b>" + d.data.name + "</b>";
		tooltip
			.html(html)
			.style("left", (event.pageX - 5) + "px")
			.style("top", (event.pageY + 25) + "px")
	};
	const hide_tooltip = function (event, d) {
		tooltip
			.style("opacity", 0)
		d3.select(this)
			.style("opacity", 1)
	};


	d3.json(inputDataFile)
		.then((data, error) => {
			if (error) {
				console.log("Error loading json file", error)
			} else {

				if (isZoomed) {
					hierarchyData = currentNode;
				} else {
					hierarchyData = data;
				}

				getHierachy = function (mapType) {
					let hierachy = d3.hierarchy(hierarchyData)
						.sum(d => mapType == 'snap' ? checkIfLeave(d, 'snap') : checkIfLeave(d, 'total'))
						.sort((a, b) => mapType == 'snap' ? checkIfLeave(b, 'snap') - checkIfLeave(a, 'snap') : checkIfLeave(b, 'total') - checkIfLeave(a, 'total'));

					return hierachy
				}

				//Create an empty treemap object
				root = d3.treemap()
					.tile(d3.treemapResquarify)
					.size([w, h])
					.paddingTop(topPad)
					.paddingRight(otherPad)
					.paddingLeft(otherPad)
					.paddingBottom(otherPad)
					.round(true)
					(getHierachy(mapType));

				//Attach <g> elements, each <g> element is a node in the json data 
				var cell = svg.selectAll("g")
					.data(root.descendants())
					.join('g')
					.attr("class", "cell")
					.attr("width", d => d.x1 - d.x0 == 0 ? d.x1 - d.x0 : d.x1 - d.x0 - 1)
					.attr("height", d => d.y1 - d.y0 == 0 ? d.y1 - d.y0 : d.y1 - d.y0 - 1)
					.attr("transform", d => `translate(${d.x0},${d.y0})`)
					.style("width", w + "px")
					.style("height", h + "px")
					.on('click', zoom)
					.on("touchstart", show_tooltip)
					.on('touchmove', move_tooltip)
					.on("touchend", hide_tooltip)

					.on("mouseover", show_tooltip)
					.on("mousemove", move_tooltip)
					.on("mouseleave", hide_tooltip)

				//Draw <rect> within each of <g> created element above
				cell.append("rect")
					.transition()
					.duration(700)
					.styleTween("fill", () => (t) => `hsl(${t * 160},100%,95%)`)
					.style("left", (d) => d.x0 + "px")
					.style("top", (d) => d.y0 + "px")
					.style("width", (d) => Math.max(0, d.x1 - d.x0 - 1) + "px")
					.style("height", (d) => Math.max(0, d.y1 - d.y0 - 1) + "px")

					.attr("class", "cell")
					.transition()
					// .delay(function (d, i) { return i * 0.6; }) //Add some treemap drawing animation
					.duration(700)
					.ease(d3.easeCubicOut)
					.style("fill", function (d) { return (!d.children || d.children.length == 0) ? color(d.data.ratio) : staticColor[d.data.type]; })

				//Draw <text> within each of <g> created element above
				var textCell = cell.append("text")
					.attr("class", function (d) { return d.data.type; })
					.attr("dx", function (d) { return d.data.type === 'county' ? ".3em" : ".1em"; })
					.attr("dy", ".9em")
					.attr("text-anchor", "start");

				textCell.each(appendName);


				/*
				* Add the state or county name, if there is room. If it is a state and there is no room, use the state two-letter code.
				*/
				function appendName(d, i) {
					d3.select(this).append("svg:tspan")
					if (d.data.type === 'state') {
						var showLong;
						d3.select(this).append("svg:tspan")
							.text(d.data.name)
							.classed("long-name", true)
							.style("display", function (d) {
								d.w = d3.select(this).node().getComputedTextLength();
								return (showLong = (d.x1 - d.x0 > d.w)) ? null : "none";
							});
						d3.select(this).append("svg:tspan")
							.text(d.data.abbrev)
							.classed("short-name", true)
							.style("display", function () { return showLong ? "none" : null; });
					}
					else {
						d3.select(this).text(d.data.name)
							.style("display", function (d) {
								d.w = d3.select(this).node().getComputedTextLength();
								//Do not display text if it's larger than the box's width and height 
								return (d.x1 - d.x0 > d.w) && (d.y1 - d.y0 > 9) ? null : "none";
							});
					}
				}
			}
			hide_spinner()
		})

}

updateTreemap()
