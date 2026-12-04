#
# This file is part of the PyMeasure package.
#
# Copyright (c) 2013-2025 PyMeasure Developers
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in
# all copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN
# THE SOFTWARE.
#


from time import sleep
from pymeasure.instruments import Instrument, SCPIMixin
from pymeasure.instruments.validators import (
    strict_discrete_range,
    strict_discrete_set,
    truncated_discrete_set,
    truncated_range,
    strict_range,
)
from pymeasure.instruments.channel import Channel

from io import StringIO
import numpy as np
import binascii
import pandas as pd
import re

import pint
from pint import UnitRegistry
ureg = UnitRegistry()
ureg = UnitRegistry()
GHz = ureg.GHz
MHz = ureg.MHz
kHz = ureg.kHz
Hz = ureg.Hz
sec = ureg.s



class TraceChannel(Channel):
    """A channel for adressing traces on the AgilentE4440A."""

    trace_mode = Instrument.setting(
    # trace_mode = Instrument.control(
        ":Trac{ch}:MODE %s;",
        # ":Trac{ch}:MODE?;",
        """Sets the provided trace number to the specified mode""",
        validator=strict_discrete_set,
        values=["WRIT", "MAXH", "MINH", "VIEW", "BLAN",
            "VID", "POW"],
        # values=[0, 1, 2, 3, 4],
        # set_process=lambda v:["WRIT", "MAXH", "MINH", "VIEW", "BLAN"][v],
    )   

    

    def clr_write(self):
        """Sets the provided trace number to clear write mode"""
        self.trace_mode = "WRIT"
        
    def max_hold(self):
        """Sets the provided trace number to max hold mode"""

        self.trace_mode = "WRIT"
        sleep(0.02)  
        self.trace_mode = "MAXH"
    
    def min_hold(self):
        """Sets the provided trace number to min hold mode"""
        self.trace_mode = "MINH"
    
    def view(self):
        """Sets the provided trace number to view mode"""
        self.trace_mode = "VIEW"

    def blank(self):
        """Sets the provided trace number to blank mode"""
        self.trace_mode = "BLAN" 
    
    def vidAVG(self):
        """Sets the provided trace number to blank mode"""
        self.trace_mode = "VID" 
    
    def powAVG(self):
        """Sets the provided trace number to blank mode"""
        self.trace_mode = "POW" 

    

class RigolDSA815(SCPIMixin, Instrument):
    """Represents the Rigol DSA815 Spectrum Analyzer
    and provides a high-level interface for taking scans of
    high-frequency spectrums
    """ 
    

    num_format_local = None

    def __init__(self,adapter, name="Rigol DSA815 Spectrum Analyzer",
                 read_termination="\n",
                 write_termination="\n",
                 timeout=5000,
                 **kwargs):
        super().__init__(
            adapter,
            name,   
            read_termination=read_termination,
            write_termination=write_termination,
            timeout=timeout,
            **kwargs
        )
        # check if the unit registry is passed in the kwargs


    trace1 = Instrument.ChannelCreator(TraceChannel, 1)
    trace2 = Instrument.ChannelCreator(TraceChannel, 2)
    trace3 = Instrument.ChannelCreator(TraceChannel, 3)

    
    def max_points(self):
        return 601
    start_frequency = Instrument.control(
        ":SENS:FREQ:STAR?",
        ":SENS:FREQ:STAR %g",
        """ A floating point property that represents the start frequency
        in Hz. This property can be set.
        """,
        # validator=strict_range,
        # values=[9000, 15*1e9],       
        set_process=lambda v: (v.to("Hz").magnitude if hasattr(v, "magnitude") else v),
    )
    
    stop_frequency = Instrument.control(
        ":SENS:FREQ:STOP?",
        ":SENS:FREQ:STOP %g",
        """ A floating point property that represents the stop frequency
        in Hz. This property can be set.
        """,
        set_process=lambda v: (v.to("Hz").magnitude if hasattr(v, "magnitude") else v),
        # validator=strict_range,
        # values=[9000, 15*1e9],
        # get_process=lambda x: np.float32(re.search("[0-9]+\.[0-9]+", x).group())
        # * np.power(10, int(re.search("\+([0-9]{3}])", x).group())),
    )

    frequency_step = Instrument.control(
        ":SENS:FREQ:CENT:STEP:INCR?",
        ":SENS:FREQ:CENT:STEP:INCR %g",
        """ A floating point property that represents the frequency step
        in Hz. This property can be set.
        """,
    )
    center_frequency = Instrument.control(
        ":SENS:FREQ:CENT?;",
        ":SENS:FREQ:CENT %g;",
        """ A floating point property that represents the center frequency
        in Hz. This property can be set.
        """,
        set_process=lambda x: (x.to("Hz").magnitude if hasattr(x, "magnitude") else x),
        # validator=strict_range,
        # values=[9000, 15*1e9],
        # cast=int,
    )

    span = Instrument.control(
        ":SENS:FREQ:SPAN?;",
        ":SENS:FREQ:SPAN %g;",
        """ A floating point property that represents the span
        in Hz. This property can be set.
        """,
    )

    def marker_peak (self,trace = 1):
        
        """ A command that sets the marker to the peak value.""",

        self.write(f":CALC:MARK{trace}:MAX:MAX"),
            

    def full_span(self):
        """Sets the span to the full span of the instrument."""
        self.write(":SENS:FREQ:SPAN:FULL")

    def last_span(self):
        """
        A command that sets the span to the previous span.
        """
        self.write(":SENS:FREQ:SPAN:PREV")

    TG_State = Instrument.control(
        ":OUTPut:STATe?;",
        ":OUTPut:STATe %s;",
        """Tracking generator state. ON or OFF.""",
        validator=strict_discrete_set,
        values=["ON", "OFF", 0, 1],
    )

    TG_Power = Instrument.control(

        ":SOUR:POW:LEV:IMM ?",
        ":SOUR:POW:LEV:IMM %g",
        """Tracking generator power level.""",
        validator=truncated_discrete_set,
        values=[-20,0],
    )

    TG_Lvl_Offset = Instrument.control(

        ":SOUR:CORR:OFF ?",
        ":SOUR:CORR:OFF %g",
        """Tracking generator level offset.""",
        validator=truncated_discrete_set,
        values=[-200,200],
    )

    TG_Norm_State = Instrument.control(
        ":CALC:NTD?",
        ":CALC:NTD %s",
        """Tracking generator normalization state. ON or OFF.""",
        validator=strict_discrete_set,
        values=["ON", "OFF", 0, 1],
    )

    TG_Norm_Ref_Lvl = Instrument.control(
        
        ":DISP:WIN:TRAC:Y:SCAL:NRL ?;",
        ":DISP:WIN:TRAC:Y:SCAL:NRL %g;",
        """Tracking generator normalization reference level.""",
        validator=strict_range,
        values=[-200,200],
    )


    # Measurement commands
    def QP_measurement(self, frequency:float, rbw:float, vbw:float, peak = None, points = None, span:float = 20e3):

        self.center_frequency = frequency
        self.resolution_bandwidth = rbw
        self.video_bandwidth = vbw
        self.span = span
        self.detector_type = "QPE"

        self.trace1.max_hold()

        
        sleep (max(self.sweep_time * 1.5, 3))
        self.marker_peak(1)
        qpf = float(self.ask("calc:mark1:x?"))
        qpv = float(self.ask("calc:mark1:y?"))

        return qpf, qpv

    def AVG_measurement(self, frequency:float, rbw:float, vbw:float, peak = None, points:int = 8001, span:float = 500e3):

        self.center_frequency = frequency
        self.resolution_bandwidth = rbw
        self.video_bandwidth = vbw
        self.span = span
        self.detector_type = "VAV"
        sleep(0.2)
        self.trace1.max_hold()
        sleep (max(self.sweep_time * 1.5, 3))
        self.marker_peak(1)
        avgf = float(self.ask("calc:mark1:x?"))
        avgv = float(self.ask("calc:mark1:y?"))
        return avgf, avgv

    def PK_measurement(self, 
                       frequency:float = None,
                       start:float = None, 
                       stop:float = None, 
                       rbw:float = None, 
                       vbw:float = None, 
                       span:float = None, 
                       ref_level:float = None, 
                       attenuation:float = None, 
                       points:int = 8001, 
                       dwell:float = 3, 
                       units = "DBUV"):

        self.measure_units = units
        self.detector_filter = "ON"
        if start is not None and stop is not None:
            self.start_frequency = start
            self.stop_frequency = stop
        elif span is not None and frequency is not None:
            self.center_frequency = frequency
            self.span = span
        else:
            raise ValueError("Either start and stop frequencies or span and center frequency must be specified.")
        self.resolution_bandwidth = rbw
        self.video_bandwidth = vbw
        self.detector_type = "POS"
        self.frequency_points = points
        if attenuation is not None:
            self.attenuation = attenuation
        if ref_level is not None:
            self.ref_level = ref_level
        sleep(0.2)
        self.trace1.clr_write()
        self.trace1.max_hold()
        if dwell is not None:
            sleep (dwell + 0.2)
        else: 
            sleep (self.sweep_time * 1.5)
        self.marker_peak(1)
        pkf = float(self.ask("calc:mark1:x?"))
        sleep(0.2)
        pkv = float(self.ask("calc:mark1:y?"))
        return pkf, pkv

    # sweep commands
    frequency_points = Instrument.control(
        ":SENSe:SWEEp:POINts?;",
        ":SENSe:SWEEp:POINts %g;",
        """ An integer property that represents the number of frequency
        points in the sweep. This property can take values from 101 to 8192.
        """,
        validator=truncated_range,
        values=[101, 8192],
        cast=int,
    )
    sweep_time = Instrument.control(
        ":SENS:SWE:TIME?;",
        ":SENS:SWE:TIME %g;",
        """ A floating point property that represents the sweep time
        in seconds. This property can be set.
        """,
    )
    number_of_segments = Instrument.measurement(
        ":SENS:SWEep:SEGMent:COUNT?;",
        """ An integer property that represents the number of segments
        in the sweep. This property is read-only.
        """,
    )
    set_all_segments_sst = Instrument.control(
        ":SENS:SWE:SEGM:DATA? SST;",
        ":SENS:SWE:SEGM:DATA SST,%g;",
        """ A command that sets all the segments of a sweep, at once, with a string.
        format is start, stop, rbw, vbw, points, time
        """,
    )
    set_all_segments_csp = Instrument.control(
        ":SENS:SWE:SEGM:DATA? CSP;",
        ":SENS:SWE:SEGM:DATA CSP,%g;",
        """ A command that sets all the segments of a sweep, at once, with a string.
        format is center, span, rbw, vbw, points, time
        """,
    )
    merge_segments_sst = Instrument.setting(
        ":SENS:SWE:SEGM:DATA:MERge SST %g;",
        """
        A command that merges the data with current the segments of a sweep with a string.
        format is start, stop, rbw, vbw, points, time
        """,
    )
    merge_segments_csp = Instrument.setting(
        ":SENS:SWE:SEGM:DATA:MERge CSP %g;",
        """
        A command that merges the data with current the segments of a sweep with a string.
        format is center, span, rbw, vbw, points, time
        """,
    )

    def delete_segments(self):
        """Deletes all the segmented sweep data."""
        self.write(":SENS:SWE:SEGM:DEL")

    delete_segment = Instrument.setting(
        ":SENS:SWE:SEGM:DEL %g;",
        """
        Deletes the specifed segment of a sweep.""",
    )

    # Sensor commands
    # dectector commands
    resolution_bandwidth = Instrument.control(
        ":SENS:BAND:RES?;",
        ":SENS:BAND:RES %g;",
        """ A floating point property that represents the resolution bandwidth
        in Hz. This property can be set.
        """,
        set_process=lambda v: (v.to("Hz").magnitude if hasattr(v, "magnitude") else v),
    )

    video_bandwidth = Instrument.control(
        ":SENS:BAND:VID?;",
        ":SENS:BAND:VID %g;",
        """ A floating point property that represents the video bandwidth
        in Hz. This property can be set.
        """,
        set_process=lambda v: (v.to("Hz").magnitude if hasattr(v, "magnitude") else v),
    )

    ref_level = Instrument.control(
        ":DiSP:WIN:TRAC:Y:SCAL:RLEV?;",
        ":DiSP:WIN:TRAC:Y:SCAL:RLEV %g;",
        """ A floating point property that represents the reference level of the
        display in current units. This property can be set.""",
        cast=float,
    )
    
    attenuation = Instrument.control(
        ":SENS:POW:ATT?;",
        ":SENS:POW:ATT %g;",
        """ A floating point property that represents the input attenuation
        in dB. This property can be set.
        """,
        validator=truncated_discrete_set,
        values=range(0, 70, 2),
        cast=int,
    )

    input_coupling = Instrument.control(
        ":inp:coup?;",
        ":inp:coup %s;",
        """ A string property that represents the input coupling
        This property can be set.
        """,
        validator=strict_discrete_set,
        values=["AC", "DC"],
    )

    resolution_bandwidth_auto = Instrument.control(
        ":SENS:BAND:RES:AUTO?;",
        ":SENS:BAND:RES:AUTO %g;",
        """ A boolean property that represents the resolution bandwidth
        auto mode. This property can be set.
        """,
    )
    video_bandwidth_auto = Instrument.control(
        ":SENS:BAND:VID:AUTO?;",
        ":SENS:BAND:VID:AUTO %g;",
        """ A boolean property that represents the video bandwidth
        auto mode. This property can be set.
        """,
    )
    video_resolution_bandwidth_ratio = Instrument.control(
        ":SENS:BAND:VID:RAT?;",
        ":SENS:BAND:VID:RAT %g;",
        """ A floating point property that represents the video to resolution
        bandwidth ratio. This property can be set.
        """,
    )
    video_resolution_bandwidth_ratio_auto = Instrument.control(
        ":SENS:BAND:VID:RAT:AUTO?;",
        ":SENS:BAND:VID:RAT:AUTO %g;",
        """ A boolean property that represents the video to resolution
        bandwidth ratio auto mode. This property can be set.
        """,
    )
    detector_auto = Instrument.control(
        ":SENS:DET:AUTO?;",
        ":SENS:DET:AUTO %g;",
        """ A boolean property that represents the detector auto mode.
        This property can be set.
        """,
    )

    detector_filter = Instrument.control(
        ":BAND:EMIF:STAT?;",
        ":BAND:EMIF:STAT %s;",
        """ A boolean property that represents the EMI filter status.
        This property can be set.
        """,
        validator=strict_discrete_set,
        values=[0, 1, "ON", "OFF"],
    )

    detector_type = Instrument.control(
        ":SENS:DET:?;",
        ":SENS:DET %s;",
        """ A string property that represents the detector type.
        This property can be set.
        """,
        validator=strict_discrete_set,
        values=["NEG", "POS", "SAMPL", "NORM", "RMS","QPE","VAV"],
    )

    average_type = Instrument.control(
        ":SENS:AVER:TYPE?;",
        ":SENS:AVER:TYPE %g;",
        """ A string property that represents the average type. LPOW is log power
        and POW is linear power. This property can be set.
        """,
        validator=strict_discrete_set,
        values=["LPOW", "POW"],
    )



    qp_detector_gain = Instrument.control(
        ":SENS:POW:QPG?;",
        ":SENS:POW:QPG %g;",
        """ Turn on or off the linear x10 gain stage in the quasi-peak and emi average detector only valid with the emi detector enabled.
        This property can be set.
        """,
        validator=strict_discrete_set,
        values=[0, 1, " ON", "OFF"],
    )
    
    input_attenuation_auto = Instrument.control(
        ":SENS:POW:ATT:AUTO?;",
        ":SENS:POW:ATT:AUTO %g;",
        """ A boolean property that represents the input attenuation
        auto mode. This property can be set.
        """,
    )
    max_mixer_power = Instrument.control(
        ":SENS:POW:MIX:RANG?;",
        ":SENS:POW:MIX:RANG %g;",
        """ A floating point property that represents the maximum mixer power
        in dBm. This property can be set.
        """,
    )

    # Measurement commands
    def measure_off(self):
        """A Command that deactivates the instrument measurement function."""
        self.write(":CONF:SAN")
   
   
    def channel_power (self):
        """ A Command that activates the instrument Channel Power Function."""
        self.write(":CONF:CHP"),
    
    channel_power_average_count = Instrument.control(
        "SENS:CHP:AVER:COUNT?;",
        "SENS:CHP:AVER:COUNT %g;",
        """ A Command that sets the number of averages for the channel power function.""",

        validator=truncated_discrete_set,
        values=[1, 1000],
    )
    channel_power_average_state = Instrument.control(
        "SENS:CHP:AVER:STATE?;",
        "SENS:CHP:AVER:STATE %s;",
        """ A Command that sets the state of the channel power averaging function.""",
        validator=strict_discrete_set,
        values=["ON","OFF",0,1],
    )
    channel_power_average_mode = Instrument.control(
        "SENS:CHP:AVER:TCON?;",
        "SENS:CHP:AVER:TCON %g;",
        """ A Command that sets the type of averaging for the channel power function.
        AVG Mode EXP - each successive data acquisition after the average count is reached is exponentially weighted.
        and combined with the existing average. EXP averaging weights new data more than old data.
        
        AVG Mode Repeat (REP) - After reaching the average count all previous data is cleared and the average count is set back to 1.""",
        validator=strict_discrete_set,
        values=["EXP","REP"],
    )
    channel_power_integration_bandwidth = Instrument.control(
        "CHP:BAND:INT?;",
        "CHP:BAND:INT %g;",
        """ A Command that sets the integration bandwidth for the channel power function.""",
    )
    channel_power_span = Instrument.control(
        "SENS:CHP:FREQ:SPAN?;",
        "SENS:CHP:FREQ:SPAN %g;",
        """ A Command that sets the span for the channel power function.""",
    )

    def OBW (self):
        self.write(":CONF:OBW"),
        """ A Command that activates the instrument Occupied Bandwidth Function.""",
    
    OBW_average_count = Instrument.control(
        "SENS:OBW:AVER:COUNT?;",
        "SENS:OBW:AVER:COUNT %g;",
        """ A Command that sets the number of averages for the Occupied Bandwidth function.""",
        validator=truncated_discrete_set,
        values=[1, 1000],
        )
    
    OBW_average_state = Instrument.control(
        "SENS:OBW:AVER:STATE?;",
        "SENS:OBW:AVER:STATE %g;",
        """ A Command that sets the state of the Occupied Bandwidth averaging function.""",
        validator=strict_discrete_set,
        values=["ON","OFF",0, 1],
        )

    OBW_average_mode = Instrument.control(
        "SENS:OBW:AVER:TCON?;",
        "SENS:OBW:AVER:TCON %g;",
         """ A Command that sets the type of averaging for the channel power function.
        AVG Mode EXP - each successive data acquisition after the average count is reached is exponentially weighted.
        and combined with the existing average. EXP averaging weights new data more than old data.
        
        AVG Mode Repeat (REP) - After reaching the average count all previous data is cleared and the average count is set back to 1.""",
        validator=strict_discrete_set,
        values=["EXP","REP"],
        )
    
    OBW_max_hold = Instrument.control(
        "SENS:OBW:MAXHOLD?;",
        "SENS:OBW:MAXHOLD %g;",
        """ A Command that sets the state of the Occupied Bandwidth maximum hold function.""",
        validator=strict_discrete_set,
        values=["ON","OFF",0, 1],
        )

    OBW_power_percent = Instrument.control(
        "SENS:OBW:POW:PERCENT?;",
        "SENS:OBW:POW:PERCENT %g;",
        """ A Command that sets the percentage of the power that the Occupied Bandwidth is measured from
        1% to 99%.""",
        validator=truncated_discrete_set,
        values=[1, 99],
        )
    
    OBW_span = Instrument.control(
        "SENS:OBW:SPAN?;",
        "SENS:OBW:SPAN %g;",
        """ A Command that sets the span for the Occupied Bandwidth function.""",
        )
    
    OBW_xdB = Instrument.control(
        "SENS:OBW:XDB?;",
        "SENS:OBW:XDB %g;",
        """ A Command that sets the level of the Occupied Bandwidth function.
        Range -100.0 dB to -0.1 dB.""",
        validator=truncated_discrete_set,
        values=[-100.0, -0.1],
        )

    




    # system commands
    

    def preset(self):
        """Reset the instrument to the preset conditions."""
        self.write("SYST:PRES")

    def persistant_reset(self):
        """Reset the instrument persistant state vakues to there factory defaults."""
        self.write("SYST:PRES:PERS")

    def save_user_preset(self):
        """Save the current instrument state as a user preset."""
        self.write("SYST:PRES:USER:SAVE")

    def abort(self):
        """
        A command that aborts the sweep or measurement in progress.
        """
        self.write("ABOR")

    def hardware_configuration(self):
        """
        A command that returns information about the current hardware in the instrument.
        """
        self.write("SYS:CONF:HARD?")

    def system_configuration(self):
        """
        A command that returns information about the configuration in the instrument.
        """
        self.write("SYS:CONF:SYST?")

    recall = Instrument.setting(
        "*RCL %g;",
        """Recall the instrument state from specified memory resgister.""",
        validator=strict_discrete_range,
        values=[2, 30],
    )
    SAVE = Instrument.setting(
        "*SAV %g;",
        """Save the instrument state to specified memory register.""",
        validator=strict_discrete_range,
        values=[2, 30],
    )

    time = Instrument.control(
        ":SENS:SWE:TIME?;",
        ":SENS:SWE:TIME %g;",
        """Set the real time clock of the instrument. <hours>,<minutes>,<seconds>""",
    )

    date = Instrument.control(
        "SYS:DATE?;",
        "SYS:DATE %g;",
        """Set the date of the instrument. <year>,<month>,<day> ####,##,##""",
    )

    preset_type = Instrument.setting(
        ":SYST:PRES:TYPE %g;",
        """ A string property that represents the preset type.
         can be set to FACT, USER, or MODE.
         """,
        validator=strict_discrete_set,
        values=["FACT", "USER", "MODE"],
    )

    # Calibration commands
    align_all = Instrument.control(
        ":CAL:ALL?;",
        ":CAL:ALL;",
        """align all the circuits of the instrument.
        requires cable to be connected from amot ref out
        """,
    )

    align_rf = Instrument.control(
        ":CAL:RF?;",
        ":CAL:RF;",
        """align the rf circuits of the instrument.
        requires cable to be connected from amot ref out
        """,
    )

    auto_rf_align = Instrument.control(
        ":CAL:AUTO:MODE?;",
        ":CAL:AUTO:MODE %g;",
        """ Detemines whether or not the RF alignment is included in the auto calibration.""",
        validator=strict_discrete_set,
        values=["ALL", "NRF"],
    )

    auto_align = Instrument.control(
        ":CAL:AUTO?;",
        ":CAL:AUTO %g;",
        """ Turns auto alignment on or off.""",
        validator=strict_discrete_set,
        values=["ON", "OFF", 0, 1],
    )
    # configuration commands
    # display commands
    viewing_angle = Instrument.control(
        ":DISP:ANGL?;",
        ":DISP:ANGL %g;",
        """ A property that changes the veiwing angle of the instrument.""",
        validator=strict_discrete_range,
        values=[1, 7],
    )

    display_time_format = Instrument.control(
        ":DISP:ANN:CLOCK:DATE:FORMAT?;",
        ":DISP:ANN:CLOCK:DATE:FORMAT %g;",
        """ A property that represents the date format of the instrument.""",
        validator=strict_discrete_set,
        values=["MDY", "DMY"],
    )

    display_time = Instrument.control(
        ":DISP:ANN:CLOCK?;",
        ":DISP:ANN:CLOCK %g;",
        """Turn off or on the time display on the instrument.""",
        validator=strict_discrete_set,
        values=["ON", "OFF", 0, 1],
    )

    display_title = Instrument.control(
        ":DISP:ANN:TITLE:DATA?;",
        ":DISP:ANN:TITLE:DATA %g;",
        """Set the text of the title display on the instrument.""",
    )

    display = Instrument.setting(
        ":DISP:ENABLE %g;",
        """Turn off or on the display on the instrument.""",
        validator=strict_discrete_set,
        values=["ON", "OFF", 0, 1],
    )
    # Mesurement commands
    # Fetch commands
    # Mass memory commands
    catalog = Instrument.setting(
        ":MMEM:CAT? %g;",
        """A command that returns the list of mass memory files in specified drive.""",
        validator=strict_discrete_set,
        values=["A:", "C:"],
    )

    def copy_file(self, source, destination):
        """
        A command that copies a file to another.
        """
        self.write(":MMEM:COPY %s,%s" % (source, destination))
        
    def send_file(self, filename, data_block):
        """
        A command that sends a file to the instrument.
        """
        self.write(f":MMEM:DATA {filename},{data_block}")

    def recive_file (self, filename):
        
        return self.adapter.connection.query_binary_values(
                f":MMEM:DATA? \"{filename}\";",
                datatype="s",
                container=bytes,
            )
        

    delet_file = Instrument.setting(
        ":MMEM:DEL \"%s\";",
        """A command that deletes a file from the mass memory.""",
    )

    save_screen = Instrument.setting(
        ":MMEM:STOR:SCR \"%s\" ;",
        """Save the current screen to the specified mass memory. eg C:myscreen.gif""",
    )
   
    full_screen = Instrument.setting(
        ":DISP:FSCR %g ;",
        """ Turn full screen OFF or ON""",
        validator=strict_discrete_set,
        values=["ON", "OFF", 0, 1],
        )

    screen_annotation = Instrument.setting(
        ":DISP:ANN:DATA %s ;",
        """ Set the annotation on the screen""",
    )

    def get_screen(self, annotation=None):
        """
        A command that returns the contents of the screen.
        """
        if annotation is not None:
            self.screen_annotation = annotation
        
        pic = "C:\\TEMP.GIF" # path must be less than a certain amount of characters
        self.full_screen = 1
        self.save_screen = pic
        data = self.recive_file (pic)
        self.delet_file = pic
        self.full_screen = 0
        return data

    # Format commands
    byte_order = Instrument.control(
        ":FORM:BORD?;",
        ":FORM:BORD %s;",
        """ A property that controls the binary data byte order for transfer.""",
        validator=strict_discrete_set,
        values=["NORM", "SWAP"],
    )

    num_format = Instrument.control(
        ":FORM:DATA?;",
        ":FORM:DATA %s;",
        """ A property that controls the numerical data format for transfer.""",
        validator=strict_discrete_set,
        values=["ASC", "ASCII", "INT,32", "REAL,32", "REAL,64"],
    )
    # hard copy commands
    # initaite commands
    # input commands
    # unit commands
    measure_units = Instrument.control(
        ":UNIT:POW?;",
        ":UNIT:POW %s;",
        """ A property that controls the units Y Axis Unit of the Instrument.
        The available units are DBM, DBMV, DBUV, V, W, DVUA, A.""",
        validator=strict_discrete_set,
        values=["DBM", "DBMV", "DBUV", "V", "W"]
    )
    # trigger commands
    trigger_source = Instrument.control(
        ":TRIG:SOUR?;",
        ":TRIG:SOUR %s;",
        """ A property that controls the trigger source.
        IMM = Free Run, VID = Video, LINE = Line, EXT = External
        If external is selected, need to set slope""",
        validator=strict_discrete_set,
        values=["IMM", "VID", "LINE", "EXT"],
    )

    video_trigger_level = Instrument.control(
        ":TRIG:VID:LEV?;",
        ":TRIG:VID:LEV %g;",
        """ A property that controls the video trigger level.""",
    )

    external_slope = Instrument.control(
        ":TRIG:EXT:SLOP?;",
        ":TRIG:EXT:SLOP %s;",
        """ A property that controls the external trigger slope.
        POS = Positive, NEG = Negative
        """,
        validator=strict_discrete_set,
        values=["POS", "NEG"],
    )

    # trace commands

    def copy_trace(self, source, destination):
        """Copy a trace from one trace to another."""
        source = strict_discrete_set(source, [1, 2, 3])
        destination = strict_discrete_set(destination, [1, 2, 3])
        self.write(f":COPY:TRAC TRACE{source},TRACE{destination}")

    # def transfer_trace(self, destination, trace_data):
    #     """Transfer a trace from the controller to the instrument."""

    #     destination = strict_discrete_set(destination, [1,2 , 3,])
    #     self.write(f":TRAC TRACE{source})

    def get_trace(self, trace):
        """Get a trace from the instrument."""
        trace = strict_discrete_set(trace, [1, 2, 3])
        return self.ask(f":TRAC? TRACE{trace}")

    get_raw_trace = Instrument.measurement(
        ":TRAC? rawtrace;",
        """Get raw trace from the instrument.""",
    )
    peak = Instrument.measurement(
        ":TRAC:MATH:PEAK?;",
        """Get peaks from the instrument.""",
    )
    peaks_number = Instrument.measurement(
        ":TRAC:MATH:PEAK:POIN?;",
        """Get the number of peaks from the instrument.""",
    )
    peak_sorting = Instrument.control(
        ":TRAC:MATH:PEAK:SORT?;",
        ":TRAC:MATH:PEAK:SORT %g;",
        """ determine werther to sort peaks by frequency or amplitude""",
        validator=strict_discrete_set,
        values=["FREQ", "AMPL"],
    )
    peak_threshold = Instrument.control(
        ":TRAC:MATH:PEAK:THRES?;",
        ":TRAC:MATH:PEAK:THRES %g;",
        """ determine werther to sort peaks by frequency or amplitude""",
        validator=strict_discrete_set,
        values=["FREQ", "AMPL"],
    )
    peak_width = Instrument.control(
        ":TRAC:MATH:PEAK:WID?;",
        ":TRAC:MATH:PEAK:WID %g;",
        """ determine werther to sort peaks by frequency or amplitude""",
        validator=strict_discrete_set,
        values=["FREQ", "AMPL"],
    )
    peak_width_units = Instrument.control(
        ":TRAC:MATH:PEAK:WID:UNIT?;",
        ":TRAC:MATH:PEAK:WID:UNIT %g;",
        """ determine werther to sort peaks by frequency or amplitude""",
        validator=strict_discrete_set,
        values=["POINTS", "SECONDS"],
    )
    peak_width_type = Instrument.control(
        ":TRAC:MATH:PEAK:WID:TYPE?;",
        ":TRAC:MATH:PEAK:WID:TYPE %g;",
        """ determine werther to sort peaks by frequency or amplitude""",
        validator=strict_discrete_set,
        values=["PEAK", "RMS"],
    )
    peak_width_type = Instrument.control(
        ":TRAC:MATH:PEAK:WID:TYPE?;",
        ":TRAC:MATH:PEAK:WID:TYPE %g;",
        """ determine werther to sort peaks by frequency or amplitude""",
        validator=strict_discrete_set,
        values=["PEAK", "RMS"],
    )

    @property
    def frequencies(self):
        """Returns a numpy array of frequencies in Hz that
        correspond to the current settings of the instrument.
        """
        return np.linspace(
            self.start_frequency,
            self.stop_frequency,
            int(self.frequency_points),
        )

    def trace(self, number=1):
        """Returns a numpy array of the data for a particular trace
        based on the trace number (1, 2, or 3).
        """
        if self.num_format_local != "ASCII":
            self.num_format_local = "ASCII"
            self.write(":FORMat:TRACe:DATA ASCII;")

        sleep(0.1)
        data = np.loadtxt(
            StringIO(re.sub("#\\d* ", "", self.ask(":TRACE:DATA? TRACE%d " % number))),
            delimiter=",",
            dtype=np.float64,
        )
        return data
    
    def bin_trace(self, number=1):
        """Returns a numpy array of the data for a particular trace
        based on the trace number (1, 2, or 3).
        """
        if self.num_format_local != "ASCII":
            self.num_format_local = "ASCII"
            self.write(":FORMat:TRACe:DATA ASCII;")

        sleep(0.1)
        data = np.loadtxt(
            StringIO(re.sub("#\\d*  ", "", self.ask(":TRACE:DATA? TRACE%d " % number))),
            delimiter=",",
            dtype=np.float64,
        )
        return data
    
    # def bin_trace(self, number=1):
    #     """Returns a numpy array of the data for a particular trace
    #     based on the trace number (1, 2, or 3).
    #     """
        
    #     if self.num_format_local != "REAL,64":
    #         self.num_format = "REAL,64" 
    #         self.num_format_local = "REAL,64"
    #         self.write(":FORM:BORD SWAP;") 
        
    #     self.write(f":TRAC? TRACE{number};")
       
    #     # print("getting binary data")
    #     # print(self.read_bytes(1))
    #     self.read_bytes(1)
    #     # read the number of characters in the header
    #     D = int(self.read_bytes(1))
    #     # print(D)
    #     # read the header
    #     header = int(self.read_bytes(D))
    #     # print(header)
    #     # read the binary data
    #     data = self.read_bytes(header)
    #     self.read_bytes(1)  # read the termination character
    #     # print(self.read_bytes(1))
    #     # convert the binary data to a numpy array
    #     trace = np.frombuffer(data, dtype=np.float64)
    #     return trace
            
    def screen(self, filename='rigol.bmp'):
        
        self.write(":INIT:CONT 0;")

        self.write(':PRIV:snap? BMP;')

        header = self.adapter.connection.read_bytes(11).decode()
        print(header)
        size = int(header[2:11]) #skip #9
        print(size)
        # size = 100000
        bytes_read = 0



        with open(filename, 'wb') as f:
            while bytes_read < size:
                chunk = self.adapter.connection.read_bytes(min(1024, size - bytes_read))
                f.write(chunk)
                bytes_read += len(chunk)

            f.truncate(size)  # Ensure the file is exactly the size of the data
        
        self.write(":INIT:CONT 1;")

    def screenPNG(self, filename='rigol.png'):
        self.write(":INIT:CONT 0;")
        sleep(0.5)
        try:
            image_data = self.adapter.connection.query_binary_values(
                ':PRIV:snap? PNG;',
                datatype='B',
                container=bytes,
                chunk_size=2048,
            )
            self.adapter.flush_read_buffer()
            with open(filename, 'wb') as f:
                f.write(image_data)
            # return image_data
        finally:
            sleep(0.5)
            self.write(":INIT:CONT 1;")
            sleep(0.5)



    def trace_df(self, number=1):
        """Returns a pandas DataFrame containing the frequency
        and peak data for a particular trace, based on the
        trace number (1, 2, or 3).
        """
        return pd.DataFrame(
            {
                "Frequency (Hz)": self.frequencies,
                "Peak (dB)": self.trace(number),
            }
        )
