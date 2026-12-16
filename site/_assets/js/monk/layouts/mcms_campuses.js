$(document).ready(function(){
	
	//featured events
	//load slick video via ajax
	$('body').on('click', '.slick-video', function(event) {
		event.preventDefault();
		var $this = $(this),
			mediaTitle = $this.data('title'),
			mediaType = $this.data('type'),
			mediaSRC = $this.data('src'),
			mediaImg = encodeURIComponent($this.data('image')),
			mediaExt = '';
			if(mediaType == 'file'){
				var mediaExt = mediaSRC.substr((mediaSRC.lastIndexOf('.')+1)).toLowerCase();
			}
			$this.parents('.slick-widget').slick('slickPause');
			$.ajax({
				url : '/_components/ajax/ajax-rotator-media.php',
				type: 'GET',
				data: ({title: mediaTitle, type: mediaType, src: mediaSRC, image: mediaImg, ext: mediaExt}),
				success:function(results) {
					$this.parents('.slick-slide').addClass('playing').prepend(results);
				},
				error: function(results, textStatus, jqXHR) {
					//add error messages as needed console.log(jqXHR.responseText);
				}
			});
	});
	
		
	//after slide change remove any playing video
	$('.slick-widget').on('afterChange', function(event, slick, currentSlide){
		var $thisSlick = $(this);
		if($thisSlick.find('.slick-slide.playing').length) {
			$thisSlick.find('.video').remove();
			$thisSlick.find('.slick-slide').removeClass('playing');
			$thisSlick.slick('slickPlay');
		}
	});
		
	
	//featured events
	if($('#e4-featured-events').length){
		featuredE4Slick($('#e4-featured-events'));
		
		$('body').on('change', '#group-filter', function(event) {
			event.preventDefault();
			$('#e4-featured-events-results').addClass('loading');
			$.ajax({
				url : '/_components/ajax/events_4/ajax-e4-layout-featured.php',
				type: 'GET',
				data: ({'group': this.value}),
				success: function(results) {
					$('#e4-featured-events-results').html(results).removeClass('loading');
					featuredE4Slick($('#e4-featured-events'));
				},
				error: function(data, textStatus, jqXHR) {
					//add error messages as needed console.log(jqXHR.responseText);
				}
			});
		});
	}
	
  
});


function featuredE4Slick(slick){
	//slick init and settings
	slick.slick({			
		vertical: false,
		initialSlide: 0,
		slidesToShow: 3,
		slidesToScroll: 1,
		infinite: false,
		speed: 500,
		arrows: true,
		dots: true,
		//fade: fade,
		//autoplay: autoplay,
		//autoplaySpeed: autoplaySpeed,
		pauseOnHover: false,
		prevArrow: '<button type="button" class="slick-prev"><span></span></button>',
		nextArrow: '<button type="button" class="slick-next"><span></span></button>',
		responsive: [
		{
			//match css break for lg
			breakpoint: 992,
				settings: {
					initialSlide: 0,
					slidesToShow: 1,
					slidesToScroll: 1,
					infinite: false
				}
			}
		]
	});
	
}
