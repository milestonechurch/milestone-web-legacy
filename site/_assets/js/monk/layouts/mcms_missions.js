$(document).ready(function(){
	
	/*
		Local
	*/
	
	//back clears out the area
	$('#csec-local .back').click( function(event) {
		event.preventDefault();
		$('#missions-local').hide();
		$('#local-results').html('');
		$('.col-sections').removeClass('local');
	});
	
	//load the initial content
	$('#load-local').click( function(event) {
		event.preventDefault();
		 if ($(this).parents('.col-sections').hasClass('local')) {
			$('#missions-local').hide();
			$('#local-results').html('');
			$('.col-sections').removeClass('local');
			return false;
		}
		$('.col-sections').addClass('local loading');
		var data = '';
		$.ajax({
			url : '/_components/ajax/ajax-missions-local.php',
			type: "GET",
			data: data,
			success:function(results) {
				$('#local-results').html(results);
				$('.col-sections').removeClass('loading');
				$('#missions-local').show();
				$('html, body').animate({ scrollTop: $('#missions-local').offset().top }, 500);
			},
			error: function(data, textStatus, jqXHR) {
				//add error messages as needed console.log(jqXHR.responseText);
			}
		});
	});
	
	
	
	/*
		Global
	*/
	
	//back clears out the area
	$('#csec-global .back').click( function(event) {
		event.preventDefault();
		$('#missions-global').hide();
		$('#global-results').html('');
		$('.col-sections').removeClass('global');
	});
	
	//load the initial content
	$('#load-global').click( function(event) {
		event.preventDefault();
		 if ($(this).parents('.col-sections').hasClass('global')) {
			$('#missions-global').hide();
			$('#global-results').html('');
			$('.col-sections').removeClass('global');
			return false;
		}
		$('.col-sections').addClass('global loading');
		var data = '';
		$.ajax({
			url : '/_components/ajax/ajax-missions-global.php',
			type: "GET",
			data: data,
			success:function(results) {
				$('#global-results').html(results);
				$('.col-sections').removeClass('loading');
				$('#missions-global').show();
				$('html, body').animate({ scrollTop: $('#missions-global').offset().top }, 500);
			},
			error: function(data, textStatus, jqXHR) {
				//add error messages as needed console.log(jqXHR.responseText);
			}
		});
	});
	
	
});