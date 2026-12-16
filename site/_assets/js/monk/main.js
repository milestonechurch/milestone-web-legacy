/*============================================
 * Mobile Detect
 *=============================================
*/
function mobileDetect() {

	var check = false;
	(function(a){if(/(android|bb\d+|meego).+mobile|avantgo|bada\/|blackberry|blazer|compal|elaine|fennec|hiptop|iemobile|ip(hone|od)|iris|kindle|lge |maemo|midp|mmp|netfront|opera m(ob|in)i|palm( os)?|phone|p(ixi|re)\/|plucker|pocket|psp|series(4|6)0|symbian|treo|up\.(browser|link)|vodafone|wap|windows (ce|phone)|xda|xiino/i.test(a)||/1207|6310|6590|3gso|4thp|50[1-6]i|770s|802s|a wa|abac|ac(er|oo|s\-)|ai(ko|rn)|al(av|ca|co)|amoi|an(ex|ny|yw)|aptu|ar(ch|go)|as(te|us)|attw|au(di|\-m|r |s )|avan|be(ck|ll|nq)|bi(lb|rd)|bl(ac|az)|br(e|v)w|bumb|bw\-(n|u)|c55\/|capi|ccwa|cdm\-|cell|chtm|cldc|cmd\-|co(mp|nd)|craw|da(it|ll|ng)|dbte|dc\-s|devi|dica|dmob|do(c|p)o|ds(12|\-d)|el(49|ai)|em(l2|ul)|er(ic|k0)|esl8|ez([4-7]0|os|wa|ze)|fetc|fly(\-|_)|g1 u|g560|gene|gf\-5|g\-mo|go(\.w|od)|gr(ad|un)|haie|hcit|hd\-(m|p|t)|hei\-|hi(pt|ta)|hp( i|ip)|hs\-c|ht(c(\-| |_|a|g|p|s|t)|tp)|hu(aw|tc)|i\-(20|go|ma)|i230|iac( |\-|\/)|ibro|idea|ig01|ikom|im1k|inno|ipaq|iris|ja(t|v)a|jbro|jemu|jigs|kddi|keji|kgt( |\/)|klon|kpt |kwc\-|kyo(c|k)|le(no|xi)|lg( g|\/(k|l|u)|50|54|\-[a-w])|libw|lynx|m1\-w|m3ga|m50\/|ma(te|ui|xo)|mc(01|21|ca)|m\-cr|me(rc|ri)|mi(o8|oa|ts)|mmef|mo(01|02|bi|de|do|t(\-| |o|v)|zz)|mt(50|p1|v )|mwbp|mywa|n10[0-2]|n20[2-3]|n30(0|2)|n50(0|2|5)|n7(0(0|1)|10)|ne((c|m)\-|on|tf|wf|wg|wt)|nok(6|i)|nzph|o2im|op(ti|wv)|oran|owg1|p800|pan(a|d|t)|pdxg|pg(13|\-([1-8]|c))|phil|pire|pl(ay|uc)|pn\-2|po(ck|rt|se)|prox|psio|pt\-g|qa\-a|qc(07|12|21|32|60|\-[2-7]|i\-)|qtek|r380|r600|raks|rim9|ro(ve|zo)|s55\/|sa(ge|ma|mm|ms|ny|va)|sc(01|h\-|oo|p\-)|sdk\/|se(c(\-|0|1)|47|mc|nd|ri)|sgh\-|shar|sie(\-|m)|sk\-0|sl(45|id)|sm(al|ar|b3|it|t5)|so(ft|ny)|sp(01|h\-|v\-|v )|sy(01|mb)|t2(18|50)|t6(00|10|18)|ta(gt|lk)|tcl\-|tdg\-|tel(i|m)|tim\-|t\-mo|to(pl|sh)|ts(70|m\-|m3|m5)|tx\-9|up(\.b|g1|si)|utst|v400|v750|veri|vi(rg|te)|vk(40|5[0-3]|\-v)|vm40|voda|vulc|vx(52|53|60|61|70|80|81|83|85|98)|w3c(\-| )|webc|whit|wi(g |nc|nw)|wmlb|wonu|x700|yas\-|your|zeto|zte\-/i.test(a.substr(0,4)))check = true})(navigator.userAgent||navigator.vendor||window.opera);
	return check;
}

/*============================================
 * Touch Detect
 *=============================================
*/
function touchDetect() {
  return (('ontouchstart' in window)
	|| (navigator.MaxTouchPoints > 0)
	|| (navigator.msMaxTouchPoints > 0));
}


/*============================================
 * Selectmenu
 *=============================================
*/
function selectors(){
	var changeSelectMenu = function(event, item) {
		$(this).trigger('change', item);
	};
	selectmenu();
	/*
	enquire.register("screen and (max-width: 1028px)", {//match css container breakpoint
		setup : function() {
			 selectmenu();
		},
		match : function() {
			$('#content select.sorter, .content-section select.sorter, .monkForm select').selectmenu('destroy');
		},
		unmatch : function() {
			 selectmenu();
		}
	});
	*/
	function selectmenu(){
		var menuwidth = 240;
		if($('.filters').hasClass('small') || $('#event-control-bar').length ){
			var menuwidth = 180;
		}
		$('#content select.sorter, .content-section select.sorter, .monkForm select').selectmenu({
			width: menuwidth,
			style:'dropdown',
			change: changeSelectMenu
		});
		$('.ui-selectmenu-button').append("<span class='icon-arrow-down'></span>");
	}
}


/*============================================
 * Global Stuff
 *=============================================
*/
 function global(){
	//current cookie campus
	var globalCampus = $('body').data('campus');

	//billboard
	if($('#billboard').length){
		$.getScript('https://web.archive.org/web/20260618105406id_/https://milestonechurch.com/_assets/js/monk/helpers/billboard.js')
		  .done(function( script, textStatus ) {

		  })
		  .fail(function( jqxhr, settings, exception ) {
			//console.log('error');
		});
	}
	// pages without a billboard get some special styles/treatment (except for post detail pages)
	else if ( !$('body').hasClass('postDetail') ) {
		$('body').addClass('no-billboard');
	}

	//define touch
	if(mobileDetect()||touchDetect()){
		$('html').addClass('touch-on');
	}else{
		$('html').addClass('touch-off');
	}

	//set no links
	$('a[href*="#"]').addClass('nolink');
	$('a[href=""]').addClass('nolink');

	//responsive third party vids
	$('#content, .content-section, #billboard .text').fitVids({
		ignore: '#video-player, .div-embed, .vimeoWrapper',
		customSelector: "iframe[src*='/Clients/player/videoembed.php']"
	});

	//lightbox form
	$.getScript('https://web.archive.org/web/20260826122647id_/https://milestonechurch.com/_assets/js/monk/helpers/form.js')
	  .done(function( script, textStatus ) {

	  })
	  .fail(function( jqxhr, settings, exception ) {
		//console.log('error');
	});

	//waypoints
	if($('body').hasClass('substicky')){
		var csect = $('.stickysub-section'),
			    cnav = $('#stickysub-nav'),
			    nav_height = cnav.outerHeight();

		$(window).on('scroll', function () {
		  var cur_pos = $(this).scrollTop();

		  csect.each(function() {
			var top = $(this).offset().top - nav_height,
				bottom = top + $(this).outerHeight();

			if (cur_pos >= top && cur_pos <= bottom) {
			  cnav.find('a').removeClass('active');
			  csect.removeClass('active');

			  $(this).addClass('active');
			  cnav.find('a[href="#'+$(this).attr('id')+'"]').addClass('active');
			}
		  });
		});
		var stickyHeader = new Waypoint.Sticky({
		  element: $('#stickysub')[0],
		  offset: 0,
		  handler: function(dir) {
			if (dir === 'down') {
			}
			else {
			}
		  }
		});

	}else{
		var bOffset = -1;
		if($('#billboard').length){
			if($('body').hasClass('fullBillboard')){
				var bOffset = -600;
			}else{
				var bOffset = -440;
			}
		}
		var stickyHeader = new Waypoint.Sticky({
		  element: $('#header')[0],
		  offset: bOffset,
		  handler: function(dir) {
			if($('#header').hasClass('stuck')){
				$('body').addClass('sticky-on');
			}else{
				$('body').removeClass('sticky-on');
			}
			if (dir === 'down') {

			}
			else {
			}
		  }
		});
	}

	//alert
	$('#close-alert').click( function(event) {
		event.preventDefault();
		$('#alert').hide();
	});

	//tabs
	$('.tabs').tabs();

	//accordion
	$('.accordion').accordion(
		{
        	header: "> h5",
			heightStyle: "content",
			active: false,
  			collapsible: true
      	}
	);

	//login
	$('#f1-login-form').validate({
		errorPlacement: function(error, element) {
			error.insertBefore(element);
			//error.appendTo( element.parent("td").next("td") );
		}
	});
	$('#f1-login-link').click(function(event){
		event.preventDefault();
		$('body').toggleClass('add-blur');
		$('body').toggleClass('show-login');
	});
	$('#f1-login-close').click(function(event){
		event.preventDefault();
		$('body').removeClass('add-blur show-login');
	});
	if($('#login-fail').length>0){
		$.colorbox({inline:true, href:"#login-fail", maxWidth: "75%", maxHeight: "75%"});
	}

	//form adj
	$('.monkForm > fieldset > div').each(function() {
		var $elem  = $(this),
			$desc  = $elem.find('.description'),
			$label = $elem.find('.heading');
		return $label.after($desc);
	});
	//scrolls
	$('.scrollto').click( function() {
		var pageLoc = $(this).attr('href');
		$('html, body').animate( { scrollTop: $(pageLoc).offset().top }, 550 );
		return false;
	});
	$('#scrolltop').click(function(event){
		event.preventDefault();
		$('html, body').animate({scrollTop:0}, 'slow');
	});

	//colorbox defaults
	var ua = navigator.userAgent.toLowerCase();
	var isAndroid = ua.indexOf("android") > -1;
	if (!isAndroid){
		$('.thickbox').colorbox({ iframe: true, opacity: 0.85, width: 860,height: 650,maxWidth: "75%",maxHeight: "75%" });
	}
	$('.slideshow').colorbox({slideshow: true,photo: true,preloading: true,slideshowSpeed: 5000,slideshowAuto: false});

	//window resize
	var resizeTimer = null;
	$(window).on('resize', function() {
		if (resizeTimer) clearTimeout(resizeTimer);
		resizeTimer = setTimeout(siteReset, 150);
	});
	function siteReset() {
		$('#cboxClose').click();
	}

	if( $('#feat-events-rotator').length ) {
		$rotator = $('#feat-events-rotator');
		var chosen_campus = $rotator.data("campus");
		$.get('/_components/ajax/ajax-feat-events-rotator.php', { group:chosen_campus }, function (response) {
			$rotator.html(response);
			// NOTE: slick.min.js script is included within the monklet code
			$rotator.slick({
				vertical: false,
				initialSlide: 0,
				slidesToShow: 3,
				slidesToScroll: 1,
				infinite: false,
				speed: 500,
				arrows: true,
				dots: true,
				pauseOnHover: false,
				prevArrow: '<button type="button" class="slick-prev"><span></span></button>',
				nextArrow: '<button type="button" class="slick-next"><span></span></button>',
				responsive: [
				{
					// match site's css breakpoint
					breakpoint: 1028,
						settings: {
							initialSlide: 0,
							slidesToShow: 1,
							slidesToScroll: 1,
							infinite: false
						}
					}
				]
			});
			$rotator.removeClass("loading"); // Drop the response data into desired element
		});
	}
	
	//locations link update
	$('[data-locationslink]').each(function() {
		var $anchor = $(this);
		var locationsData = $anchor.data();
		locationslink($anchor, locationsData)
	});
	function locationslink($anchor, locationsData){
		$.ajax({
			url : '/_components/ajax/ajax-locationslink.php',
			type: 'GET',
			data: locationsData,
			success:function(results) {
				if(results != 'false'){
					$anchor.attr('href', results);
				}
			},
			error: function(results, textStatus, jqXHR) {
				//add error messages as needed console.log(jqXHR.responseText);
			}
		});
	}

 }

 /*============================================
 * Navigation
 *=============================================
*/
 function navigation(){
	$('#nav-toggle').on('click', function() {
		if($('body').hasClass('show-locations')) {
			$('body').removeClass('show-locations');
			$('nav#main #locations-toggle').removeClass('active');
		}else{
			$('body').toggleClass('show-nav');
		}
	});
	$('#nav li a').each(function(){
		if($(this).parent().children("ul").length){
			$(this).parent().addClass('dropdown');
			var mnhref = $(this).attr('href');
			if(mnhref==''||mnhref=='#'){
				$(this).addClass('open');
			}else{
				$(this).append('<span class="open"><i></i></span>');
			}
		}
	});
	$('#nav li.dropdown .open').on('click', function(event){
		var current = $(this).closest('li').first();
		current.toggleClass('active');
		event.preventDefault();
	});
	$('#locations-toggle').on('click', function(event) {
		event.preventDefault();
		$('body').toggleClass('show-locations');
	});
	$('#search_go').on('click', function(event) {
		event.preventDefault();
		if ($('#search_term').is(':hidden')) {
			$('#searchForm').addClass('on');
			$('#search_term').fadeIn(200);
		}
		else {
			if ($('#search_term').val().length < 1){
				$('#searchForm').removeClass('on');
				$('#search_term').fadeOut(200);
			}else{
				$('#searchForm').submit();
			}
		}
	});
 }

/*============================================
 * Monklets
 *=============================================
*/
 function monklets(){


	//missions filter
	if($('#managedmissions-filter').length){
		$('#managedmissions-filter').html('').addClass('loading');
		$.ajax({
			url : '/_components/ajax/ajax-missiontrips.php',
			type: 'GET',
			success:function(results) {
				$('#managedmissions-filter').removeClass('loading').html(results);
				$('#managedmissions-filter').after('<div id="managedprofiles" />');
				selectors();
				$('#managedmissions').change(function(event){
					event.preventDefault();
					if (this.value != '') {
						var trip = this.value;
						$('#managedprofiles').html('').addClass('loading');
						$.ajax({
							url : '/_components/ajax/ajax-missionprofiles.php',
							type: 'GET',
							data: ({id: trip}),
							success:function(results) {
								$('#managedprofiles').removeClass('loading').html(results);
							},
							error: function(results, textStatus, jqXHR) {
								//add error messages as needed console.log(jqXHR.responseText);
							}
						});
					} else {
						$('#managedprofiles').html('');
					}
				});
			},
			error: function(results, textStatus, jqXHR) {
				//add error messages as needed console.log(jqXHR.responseText);
			}
		});
	}

	//countdown
	if($('body').data('countdown')){
		var countdownLink = $('body').data('countdown-link');
		$('#header').prepend('<div id="countdown-wrap"><div id="countdown" data-link="'+countdownLink+'" /></div>');
		$.getScript( "https://web.archive.org/web/20260612072915id_/https://milestonechurch.com/_assets/js/monk/helpers/countdown.js" )
		  .done(function( script, textStatus ) {

		  })
		  .fail(function( jqxhr, settings, exception ) {
			//console.log('error');
		});
	}

	//staff
	$('.content-section .widget.staff').each(function(){
		var $irCarousel = $(this);
		var $irID = $irCarousel.attr('id');
		var irCount = $(this).find('article').length;
		var irOn = false;
        if(mobileDetect()){
			var irShow = 1;
			irOn = true;
		}else if(irCount>3){
			var irShow = 3;
			irOn = true;
		}
		if(irOn){
			$irCarousel.find('article').height(findTallest($irCarousel.find('article')));
			$irCarousel.removeClass('list-3').addClass('has-carousel');
			$irCarousel.find('article').wrapAll('<div class="section-carousel">');
			$irCarousel.append('<span id="prev-'+$irID+'" class="carousel-prev"><i class="icon-page-left"></i></span><span id="next-'+$irID+'" class="carousel-next"><i class="icon-page-right"></i></span>');
			$irCarousel.find('.section-carousel').cycle({
				fx:'carousel',
				slides: '> article.slide',
				speed: 350,
				swipe: true,
				log: true,
				timeout: 0,
				carouselVisible:irShow,
				carouselFluid:true,
				prev:'#prev-'+$irID+'',
				next:'#next-'+$irID+'',
				after: function() {
				}
			});
		}
	});

	//video monklet
	$('body').on('click', '.play-video-lightbox', function(event) {
		event.preventDefault();
		var slug = $(this).data('slug');
		if(slug){
			$('body').addClass('add-blur');
			$.ajax({
				url : '/_components/ajax/ajax-video-lightbox.php',
				type: 'GET',
				data: ({slug: slug}),
				success:function(results) {
					$('body').prepend(results);
					//$(results).insertAfter('#video-media-bg');
					//$('#video-media-bg').removeClass('loading');
					$('#video-media-close').click( function(event) {
						event.preventDefault();
						$('body').removeClass('add-blur');
						$('#video-media').remove();
						$('#video-media-close').remove();
					});
				},
				error: function(results, textStatus, jqXHR) {
					//add error messages as needed console.log(jqXHR.responseText);
				}
			});
		}
	});

	//full width image rotator
	$('.linklist-fullwidth').each(function(){
		var $llRotator = $(this);
		var $irID = $llRotator.attr('id');
		var irCount = $(this).find('a').length;
        $llRotator.parents('.linklist-fullwidth-rotator').append('<span id="prev-'+$irID+'" class="prev"><i class="icon-page-left"></i></span><span id="next-'+$irID+'" class="next"><i class="icon-page-right"></i></span>');
		if(irCount < 2){
			$llRotator.parents('.linklist-fullwidth-rotator').find('.next').remove();
			$llRotator.parents('.linklist-fullwidth-rotator').find('.prev').remove();
		}
		$llRotator.cycle({
			fx:'fade',
			slides: '> a',
			speed: 350,
			swipe: true,
			log: true,
			timeout: 7000,
			prev:'#prev-'+$irID+'',
			next:'#next-'+$irID+'',
			after: function() {
			}
		});
	});

	//gallery
	if($('.insert-gallery').length) {
		 $.getScript('https://web.archive.org/web/20250917225625id_/https://milestonechurch.com/_assets/js/lib/lighgallery.min.js')
		  .done(function( script, textStatus ) {
			  $('.insert-gallery').each(function(){
				  var galleryID = $(this).attr('id');
				  $('#'+galleryID).lightGallery({
					  thumbnail:false,
					  animateThumb: true
				});
			});
		  })
		  .fail(function( jqxhr, settings, exception ) {
			  //console.log('error');
		  });
	}

	//campus layout
	$('.widget-campuses-load').each(function(){
		$container = $(this);
		campusLoad($container)
	});

	$(document).on("click","#campuses-load-close",function(event) {
		event.preventDefault();
		$.when($('#campuses-load-wrap').fadeOut(500))
                               .done(function() {
			$('#campuses-load-wrap').remove();
		});
    });

	$('.campuses-load').on('click', function(event) {
		event.preventDefault();
		$('#wrap').append('<div id="campuses-load-wrap"><div id="campuses-load-container"><a href="#" id="campuses-load-close"><i class="icon-close"></i></a><div id="campuses-load"></div></div></div>');
		$('#campuses-load-wrap').fadeIn();
		campusLoad($('#campuses-load'));
	});

 }

 function campusLoad($container){
	$container.html('').addClass('loading');
	$.ajax({
		url : '/_components/ajax/ajax-campuses.php',
		type: 'GET',
		success:function(results) {
			$container.html(results).removeClass('loading');
		},
		error: function(results, textStatus, jqXHR) {
			//add error messages as needed console.log(jqXHR.responseText);
		}
	});
 }
/*============================================
 * Responsive Tables
 *=============================================
*/
function tableInit(){
	function n(n){n.wrap("<div class='table-wrapper' />");var i=n.clone();i.find("td:not(:first-child), th:not(:first-child)").css("display","none"),i.removeClass("responsive-table"),n.closest(".table-wrapper").append(i),i.wrap("<div class='pinned' />"),n.wrap("<div class='scrollable' />"),e(n,i)}function i(n){n.closest(".table-wrapper").find(".pinned").remove(),n.unwrap(),n.unwrap()}function e(n,i){var e=n.find("tr"),t=i.find("tr"),a=[];e.each(function(n){var i=$(this),e=i.find("th, td");e.each(function(){var i=$(this).outerHeight(!0);a[n]=a[n]||0,i>a[n]&&(a[n]=i)})}),t.each(function(n){$(this).height(a[n])})}var t=!1,a=function(){return $(window).width()<767&&!t?(t=!0,$("table.responsive-table").each(function(i,e){n($(e))}),!0):void(t&&$(window).width()>767&&(t=!1,$("table.responsive-table").each(function(n,e){i($(e))})))};a(),$(window).on("redraw",function(){t=!1,a()}),$(window).on("resize",a)
}

/*============================================
 * Mobile Fix
 *=============================================
*/
 function mobileFix(){

	// If its mobile and there isn't a hash...
	if(mobileDetect() && !window.location.hash){
		// Set a timeout...
		setTimeout(function(){
			// Hide the address bar!
			window.scrollTo(0, 1);
		}, 0);
	}
 }


/*============================================
 * Console Fix
 *=============================================
*/
function consoleFix(){

	var method;
	var noop = function noop() {};
	var methods = [
		'assert', 'clear', 'count', 'debug', 'dir', 'dirxml', 'error',
		'exception', 'group', 'groupCollapsed', 'groupEnd', 'info', 'log',
		'markTimeline', 'profile', 'profileEnd', 'table', 'time', 'timeEnd',
		'timeStamp', 'trace', 'warn'
	];
	var length = methods.length;
	var console = (window.console = window.console || {});

	while (length--) {
		method = methods[length];

		// Only stub undefined methods.
		if (!console[method]) {
			console[method] = noop;
		}
	}
}

/*============================================
 * Initialize
 *=============================================
*/
function initialize(){

	//Site defaults
	global();

	//Navigation
	navigation();

	//Monklets
	monklets();

	//Zurb tables
	tableInit();

	//Normalize behavior on mobile devices
	mobileFix();

	//Avoid console errors in browsers that lack a console.
	consoleFix();

}

$(document).ready(function milestoneChurch() {

	//Set campus (placement here in case you want to pass campus to initialize/functions)
	$('.setcampus').on('click', function(event) {
		event.preventDefault();
		curcampus = $(this).data('campus');
		curcampusURL = $(this).attr('href');
		if(curcampus&&curcampus!='no-campus'){
			Cookies.set('campus', curcampus, { expires: 9999, path: '/' });
		}else{

		}
		if(curcampusURL){
			window.location = curcampusURL;
		}else{
			//location.reload();
		}
	});

	//Setup bulk
	initialize();

	//Enable selectmenu
	if ($('#content select.sorter, .content-section select.sorter, .monkForm select').length > 0) {
		selectors();
	}

});

/*============================================
 * Find Tallest
 *=============================================
*/
function findTallest($elements){
	var height = '';
	var height = Math.max.apply(null, $elements.map(function () {
		return $(this).height();
	}));
	return parseInt(height);
}