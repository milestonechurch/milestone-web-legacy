$(document).ready(function(){

	var eventHome = $('body').data('event-home');

	//initialize list view
	$('.list-controls').show();
	$('.list-month').hide();
	$('.list-month:eq(0)').addClass('active').show();

	//handle controls
	$('.list-month').each(function(){
		if($(this).prev('.list-month').length > 0){
		  $(this).find('.list-event-prev').addClass('hasPrev');
		}
	});
	$('.list-month').each(function(){
		if($(this).next('.list-month').length > 0){
		  $(this).find('.list-event-next').addClass('hasNext');
		}
	});

	$('.list-event-prev').click(function(){
		if($('.list-month.active').prev('.list-month').length > 0){
		  $('.list-month.active').removeClass('active').hide().prev('.list-month').addClass('active').show();
		}
	});

	$('.list-event-next').click(function(){
		if($('.list-month.active').next('.list-month').length > 0){
		  $('.list-month.active').removeClass('active').hide().next('.list-month').addClass('active').show();
		}
	});

	//featured view
	$('.featured-event:nth-child(3n)').addClass('end').after("<div class='clearfix event-row'></div>");

	//search
	var resetSearch = true;
	$('input#module-search-term').focus(function(){
		if(resetSearch){
		  $(this).val("");
		}
		resetSearch = false;
	});

	//filters
	$('#campus_select, #category_select').change(function(event){
		event.preventDefault();
		var homeurl, view, campus_filter, cat_filter;
		homeurl = $("body").data("homeurl");
		view = "/" + $("body").data("view");

		if( $(this).attr("id") == "campus_select" ) {
			campus_filter = $(this).val();
		}
		else {
			campus_filter = $("body").data("campusfilter");
		}
		if( $(this).attr("id") == "category_select") {
			cat_filter = $(this).val();
		}
		else {
			cat_filter = $("body").data("categoryfilter");
		}

		if( campus_filter.length ) {
			// if( campus_filter !== "all" ) {
				campus_filter = "/campus/"+campus_filter;
			// }
		}

		if( cat_filter.length ) {
			if( cat_filter !== "all" ) {
				cat_filter = "/category/"+cat_filter;
			}
		}

		window.location.href = (homeurl + view + campus_filter + cat_filter);
	});

	enquire.register("screen and (max-width: 64em)", {//match css container breakpoint
		match : function() {
			  $('#featured-events .event-row').remove();
			  $('#featured-events .featured-event:nth-child(2n)').after('<div class="clearfix event-row"></div>');
		},
		unmatch : function() {
	    	  $('#featured-events .event-row').remove();
		  	  $('#featured-events .featured-event:nth-child(3n)').after('<div class="clearfix event-row"></div>');
		}
	});

});