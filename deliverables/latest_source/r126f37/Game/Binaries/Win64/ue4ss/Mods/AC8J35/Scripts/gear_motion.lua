-- G04: native pose only. State contains scalar values, never UObject handles.
return function(_,valid,live,onChange)
    local states,count={},0
    local function sample(a,g,display)
        local age=a:GetGameTimeSinceCreation()
        local name=a:GetFullName()
        local key=tostring(a:GetAddress())..name
        local s=states[key]
        if not s or age<s.age then
            if count>=64 then states,count={},0 end
            s={age=age}
            states[key],count=s,count+1
        end
        s.age=age
        display=display or name:find("BP_DisplayPlane_",1,true)~=nil
        local body=a.PlaneBodyMesh
        if not valid(body) then return end
        local visible=body:IsVisible() and not body.bHiddenInGame
        local rate=-1
        if not display then
            rate=a:GetGearDownRate()
            if type(rate)~="number" or rate~=rate then return end
            s.player,s.ground=a:IsPlayerControlled(),a:IsOnGround()
            local tag=(rate<0.002 and 0 or rate>0.998 and 2 or 1)+(s.player and 4 or 0)+(s.ground and 8 or 0)+(visible and 16 or 0)
            if tag~=s.tag and not name:find("/Hangar/",1,true) then
                onChange(a,s,rate,rate,visible)
                s.tag=tag
            end
        end
        if s.last and age-s.last<0.099 then return end
        s.last=age
        local fields={name:gsub(",","_"),age,display and "display" or s.player and "control" or "scene",tostring(s.ground),rate,tostring(visible),tostring(g:IsVisible() and not g.bHiddenInGame),a:K2_GetActorRotation().Pitch}
        local function xyz(v)
            for _,x in ipairs({v.X,v.Y,v.Z}) do fields[#fields+1]=x end
        end
        xyz(a:K2_GetActorLocation())
        xyz(body:K2_GetComponentLocation())
        xyz(g:K2_GetComponentLocation())
        for _,wheel in ipairs({"c","l","r"}) do
            local bone=FName("J35_Gear_wheel_"..wheel)
            if not g:DoesSocketExist(bone) then return end
            local v=g:GetSocketTransform(bone,0).Translation
            xyz(v)
            fields[#fields+1]=v.Z-(wheel=="c" and 28.4166 or 41.2577)
        end
        print("[G04CSV] "..table.concat(fields,",").."\n")
    end
    return function(a,display)
        if not live(a) then return end
        local g=a.LandingGearOnMesh
        if not valid(g) then return end
        local ok,err=pcall(sample,a,g,display)
        if not ok then print("[G04ERR] "..tostring(err).."\n") end
        return g
    end
end
