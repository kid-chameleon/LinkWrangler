-- LinkWrangler-Auctionator plugin

--[[
Auctionator adds its Vendor / Auction / Disenchant (and Prospect, Mill) lines only to tooltips it knows:
GameTooltip, ItemRefTooltip and frames named "NotGameTooltip*". LinkWrangler's windows are none of these,
so they never get the lines. Ask Auctionator to add them from LinkWrangler's item refresh callback, which
runs after the tooltip has been drawn (and again after every reload); LinkWrangler resizes the tooltip
afterwards. Auctionator's own settings (which lines to show, Shift for stack prices) still apply.
--]]

LinkWrangler.RegisterCallback("LWAuctionator", function(_event)
	local tooltip = Auctionator and Auctionator.Tooltip
	if type(tooltip) ~= "table" or type(tooltip.ShowTipWithPricing) ~= "function" then return end

	LinkWrangler.RegisterCallback("LWAuctionator", function(frame, link)
		-- look the function up each time, in case another AddOn hooks or replaces it
		Auctionator.Tooltip.ShowTipWithPricing(frame, link, 1)
	end, "item")
end, "gameactive")
